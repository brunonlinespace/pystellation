from __future__ import annotations

import math
import time
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
    QStaticText,
    QTransform,
)
from PySide6.QtWidgets import QWidget

from .input_policy import mouse_wheel_zoom_factor, trackpad_zoom_factor, wheel_intent
from .layout3d import ForceLayout3D, Vec3
from .model import SourceNetwork
from .render_index import build_render_index


NODE_COLORS = {
    "file": (75, 138, 202),
    "class": (203, 150, 72),
    "function": (70, 169, 139),
    "method": (111, 168, 105),
    "external": (119, 130, 147),
    "unresolved": (197, 91, 91),
}
EDGE_COLORS = {
    "imports": (88, 150, 209),
    "calls": (82, 178, 150),
    "contains": (157, 174, 190),
    "inherits": (205, 151, 83),
}


@dataclass(slots=True)
class ProjectedNode:
    node_id: str
    point: QPointF
    depth: float
    radius: float


@dataclass(slots=True)
class CachedLabel:
    static_text: QStaticText
    width: float
    height: float
    ascent: float


class NetworkScene3D(QWidget):
    nodeSelected = Signal(str)
    nodeFocused = Signal(str)
    nodeLongPressed = Signal(str)
    flagChanged = Signal(str, bool)
    touchModeDetected = Signal()
    focusBackRequested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("NetworkScene")
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)
        self.setAttribute(Qt.WA_AcceptTouchEvents, True)
        self.setMinimumSize(480, 360)
        self.network = SourceNetwork("", __import__("pathlib").Path("."))
        self.positions: dict[str, Vec3] = {}
        self.yaw = -0.45
        self.pitch = 0.35
        self.zoom = 1.0
        self.pan = QPointF(0.0, 0.0)
        self.selected_id: str | None = None
        self.focus_id: str | None = None
        self.flagged_ids: set[str] = set()
        self._hover_id: str | None = None
        self._drag_start: QPoint | None = None
        self._drag_button = Qt.NoButton
        self._drag_started_on_node = False

        # Native touch state. Touch is handled explicitly instead of being
        # translated into mouse events so gestures remain predictable.
        self._touch_seen = False
        self._touch_in_progress = False
        self._touch_started_at = 0.0
        self._touch_start_positions: list[QPointF] = []
        self._touch_last_centroid: QPointF | None = None
        self._touch_last_distance = 0.0
        self._touch_max_points = 0
        self._touch_max_movement = 0.0
        self._touch_start_hit: str | None = None
        self._touch_long_press_fired = False
        self._native_gesture_active = False
        self._last_tap_at = 0.0
        self._last_tap_node: str | None = None
        self._last_tap_pos = QPointF()
        self._last_two_tap_at = 0.0
        self._last_two_tap_pos = QPointF()
        self._touch_long_press_timer = QTimer(self)
        self._touch_long_press_timer.setSingleShot(True)
        self._touch_long_press_timer.setInterval(560)
        self._touch_long_press_timer.timeout.connect(self._fire_touch_long_press)

        self._projected: dict[str, ProjectedNode] = {}
        self._layout = ForceLayout3D()

        # Renderer caches. These are rebuilt only when the network, font, or widget
        # dimensions change; none of them belongs in the per-frame hot path.
        self._degrees: dict[str, int] = {}
        self._neighbours: dict[str, set[str]] = {}
        self._metadata: dict[str, dict[str, str]] = {}
        self._background_cache: QPixmap | None = None
        self._sphere_cache: dict[tuple[str, int, bool, bool], QPixmap] = {}
        self._label_cache: dict[tuple[str, bool], CachedLabel] = {}
        self._edge_pen_cache: dict[tuple[str, str, bool], tuple[QPen | None, QPen]] = {}

        # While the user rotates/pans/zooms we temporarily use a cheaper paint path.
        # Full Pystellation Night quality is restored automatically after interaction.
        self._interacting = False
        self._quality_timer = QTimer(self)
        self._quality_timer.setSingleShot(True)
        self._quality_timer.setInterval(110)
        self._quality_timer.timeout.connect(self._restore_full_quality)

    def set_network(self, network: SourceNetwork) -> None:
        self.network = network
        self.positions = self._layout.compute(network)
        self.selected_id = None
        self.focus_id = None
        self._hover_id = None
        self._interacting = False
        self._rebuild_network_caches()
        self.fit_view()
        self.update()

    def select_node(self, node_id: str | None) -> None:
        self.selected_id = node_id if node_id in self.network.nodes else None
        self.update()

    def focus_node(self, node_id: str | None) -> None:
        if node_id and node_id in self.network.nodes:
            self.focus_id = node_id
            self.selected_id = node_id
            self.nodeFocused.emit(node_id)
            self.update()

    def clear_focus(self) -> None:
        self.focus_id = None
        self.update()

    def toggle_flag(self, node_id: str | None = None) -> bool | None:
        node_id = node_id or self.selected_id
        if not node_id:
            return None
        if node_id in self.flagged_ids:
            self.flagged_ids.remove(node_id)
            flagged = False
        else:
            self.flagged_ids.add(node_id)
            flagged = True
        self.flagChanged.emit(node_id, flagged)
        self.update()
        return flagged

    def clear_flags(self) -> None:
        if not self.flagged_ids:
            return
        self.flagged_ids.clear()
        self.update()

    def is_flagged(self, node_id: str) -> bool:
        return node_id in self.flagged_ids

    def fit_view(self) -> None:
        self.zoom = 1.0
        self.pan = QPointF(0.0, 0.0)
        self._interacting = False
        self.update()

    def reset_view(self) -> None:
        self.yaw = -0.45
        self.pitch = 0.35
        self.zoom = 1.0
        self.pan = QPointF(0.0, 0.0)
        self.focus_id = None
        self._interacting = False
        self.update()

    def _rebuild_network_caches(self) -> None:
        index = build_render_index(self.network)
        self._degrees = index.degrees
        self._neighbours = index.neighbours
        self._metadata = index.metadata
        self._sphere_cache.clear()
        self._label_cache.clear()
        self._edge_pen_cache.clear()

    def _project(self, p: Vec3, rotation: tuple[float, float, float, float]) -> tuple[QPointF, float, float]:
        cy, sy, cp, sp = rotation
        x1 = p.x * cy - p.z * sy
        z1 = p.x * sy + p.z * cy
        y2 = p.y * cp - z1 * sp
        z2 = p.y * sp + z1 * cp
        camera = 900.0
        perspective = camera / max(220.0, camera + z2)
        scale = self.zoom * perspective
        x = self.width() / 2 + self.pan.x() + x1 * scale
        y = self.height() / 2 + self.pan.y() + y2 * scale
        return QPointF(x, y), z2, scale

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, not self._interacting)
        painter.setRenderHint(QPainter.TextAntialiasing, not self._interacting)
        self._paint_background(painter)
        self._projected.clear()

        if not self.network.nodes:
            self._paint_empty_state(painter)
            return

        # Trigonometry is frame-global, not node-global.
        rotation = (
            math.cos(self.yaw),
            math.sin(self.yaw),
            math.cos(self.pitch),
            math.sin(self.pitch),
        )
        focus_neighbours = self._neighbours.get(self.focus_id, set()) if self.focus_id else set()
        for nid, pos in self.positions.items():
            point, depth, scale = self._project(pos, rotation)
            degree = self._degrees.get(nid, 0)
            radius = max(6.5, min(19.0, (7.5 + degree * 1.25) * max(0.65, min(1.45, scale))))
            self._projected[nid] = ProjectedNode(nid, point, depth, radius)

        selected_neighbours = self._neighbours.get(self.selected_id, set()) if self.selected_id else set()
        self._paint_edges(painter, focus_neighbours, selected_neighbours)
        self._paint_nodes(painter, focus_neighbours)

        # Fine inner rim: visually contains the scene without adding another panel.
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(74, 100, 125, 65), 1.0))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 10.0, 10.0)

    def _paint_background(self, painter: QPainter) -> None:
        if self._background_cache is None or self._background_cache.size() != self.size():
            self._background_cache = self._render_background_cache()
        painter.drawPixmap(0, 0, self._background_cache)

    def _render_background_cache(self) -> QPixmap:
        pixmap = QPixmap(self.size())
        pixmap.fill(Qt.transparent)
        cached = QPainter(pixmap)
        gradient = QLinearGradient(0.0, 0.0, float(max(1, self.width())), float(max(1, self.height())))
        gradient.setColorAt(0.0, QColor(8, 20, 34))
        gradient.setColorAt(0.48, QColor(7, 17, 29))
        gradient.setColorAt(1.0, QColor(4, 11, 20))
        cached.fillRect(pixmap.rect(), QBrush(gradient))

        vignette = QRadialGradient(
            QPointF(self.width() * 0.48, self.height() * 0.44),
            max(self.width(), self.height()) * 0.76,
        )
        vignette.setColorAt(0.0, QColor(40, 78, 108, 18))
        vignette.setColorAt(0.60, QColor(0, 0, 0, 8))
        vignette.setColorAt(1.0, QColor(0, 0, 0, 92))
        cached.fillRect(pixmap.rect(), QBrush(vignette))
        cached.end()
        return pixmap

    def _paint_empty_state(self, painter: QPainter) -> None:
        centre = self.rect().center()
        title_font = QFont(painter.font())
        title_font.setPointSizeF(max(15.0, title_font.pointSizeF() + 5.0))
        title_font.setWeight(QFont.DemiBold)
        painter.setFont(title_font)
        painter.setPen(QColor(226, 237, 245))
        title_rect = QRectF(0, centre.y() - 34, self.width(), 30)
        painter.drawText(title_rect, Qt.AlignCenter, "Explore a Python source network")

        body_font = QFont(painter.font())
        body_font.setPointSizeF(max(9.0, body_font.pointSizeF() - 5.0))
        body_font.setWeight(QFont.Normal)
        painter.setFont(body_font)
        painter.setPen(QColor(136, 158, 176))
        body_rect = QRectF(20, centre.y() + 4, max(0, self.width() - 40), 26)
        painter.drawText(body_rect, Qt.AlignCenter, "Open or drop a project folder or ZIP")

    def _paint_edges(
        self,
        painter: QPainter,
        focus_neighbours: set[str],
        selected_neighbours: set[str],
    ) -> None:
        viewport = QRectF(self.rect()).adjusted(-8.0, -8.0, 8.0, 8.0)
        for edge in self.network.edges:
            a = self._projected.get(edge.source)
            b = self._projected.get(edge.target)
            if not a or not b:
                continue
            line_bounds = QRectF(a.point, b.point).normalized().adjusted(-4.0, -4.0, 4.0, 4.0)
            if not line_bounds.intersects(viewport):
                continue

            adjacent_selected = bool(
                self.selected_id and (edge.source == self.selected_id or edge.target == self.selected_id)
            )
            adjacent_focus = bool(
                self.focus_id and (edge.source == self.focus_id or edge.target == self.focus_id)
            )
            unrelated_focus = bool(
                self.focus_id
                and edge.source != self.focus_id
                and edge.target != self.focus_id
                and edge.source not in focus_neighbours
                and edge.target not in focus_neighbours
            )
            unrelated_selected = bool(
                self.selected_id
                and not self.focus_id
                and edge.source != self.selected_id
                and edge.target != self.selected_id
                and edge.source not in selected_neighbours
                and edge.target not in selected_neighbours
            )

            if adjacent_selected or adjacent_focus:
                state = "active"
            elif unrelated_focus or unrelated_selected:
                state = "faded"
            else:
                state = "normal"

            glow_pen, core_pen = self._edge_pens(edge.kind, state)
            if glow_pen is not None:
                painter.setPen(glow_pen)
                painter.drawLine(a.point, b.point)
            painter.setPen(core_pen)
            painter.drawLine(a.point, b.point)

    def _edge_pens(self, kind: str, state: str) -> tuple[QPen | None, QPen]:
        key = (kind, state, self._interacting)
        cached = self._edge_pen_cache.get(key)
        if cached is not None:
            return cached

        if state == "active":
            core = QColor(101, 177, 235, 245)
            width = 2.4 if self._interacting else 2.7
        else:
            core = self._edge_color(kind)
            core.setAlpha(34 if state == "faded" else 172)
            width = (0.9 if state == "faded" else 1.35) if self._interacting else (
                1.0 if state == "faded" else 1.65
            )

        core_pen = QPen(core, width)
        core_pen.setCapStyle(Qt.RoundCap)

        # Motion path: one line only. Idle path: restore the full Pystellation Night glow.
        glow_pen: QPen | None = None
        if not self._interacting:
            if state == "active":
                glow = QColor(80, 151, 213, 75)
            else:
                glow = QColor(core)
                glow.setAlpha(8 if state == "faded" else 28)
            glow_pen = QPen(glow, width + 3.2)
            glow_pen.setCapStyle(Qt.RoundCap)

        result = (glow_pen, core_pen)
        self._edge_pen_cache[key] = result
        return result

    def _paint_nodes(self, painter: QPainter, focus_neighbours: set[str]) -> None:
        ordered = sorted(self._projected.values(), key=lambda item: item.depth, reverse=True)
        label_margin = 245.0
        viewport = QRectF(self.rect()).adjusted(-45.0, -45.0, label_margin, 45.0)

        for item in ordered:
            if not viewport.contains(item.point):
                continue
            node = self.network.nodes[item.node_id]
            flagged = item.node_id in self.flagged_ids
            faded = bool(
                self.focus_id
                and item.node_id != self.focus_id
                and item.node_id not in focus_neighbours
                and not flagged
            )
            meta = self._metadata.get(item.node_id, {})
            is_entry = meta.get("entry_primary") == "yes"
            selected = item.node_id == self.selected_id
            focused = item.node_id == self.focus_id
            hovered = item.node_id == self._hover_id
            r = item.radius + (3.0 if focused else 0.0) + (2.5 if is_entry else 0.0) + (1.0 if hovered else 0.0)

            # Expensive radial halo is useful only at rest and only for a few stateful nodes.
            if not self._interacting and not faded and (selected or focused or is_entry or hovered):
                halo = QRadialGradient(item.point, r + 10.0)
                halo_color = QColor(221, 179, 79) if is_entry else QColor(89, 168, 226)
                halo_color.setAlpha(58 if (selected or focused) else 34)
                halo.setColorAt(0.48, halo_color)
                edge_halo = QColor(halo_color)
                edge_halo.setAlpha(0)
                halo.setColorAt(1.0, edge_halo)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(halo))
                painter.drawEllipse(item.point, r + 10.0, r + 10.0)

            sprite, sprite_radius = self._sphere_sprite(node.kind, r, faded, selected or focused)
            painter.drawPixmap(
                QPointF(item.point.x() - sprite_radius - 2.0, item.point.y() - sprite_radius - 2.0),
                sprite,
            )

            if is_entry and not faded:
                painter.setBrush(Qt.NoBrush)
                painter.setPen(QPen(QColor(232, 184, 63), 2.4))
                painter.drawEllipse(item.point, r + 4.6, r + 4.6)

            if flagged:
                mast_x = item.point.x() + r * 0.42
                mast_bottom = item.point.y() - r * 0.18
                mast_top = item.point.y() - r - 10.0
                painter.setPen(QPen(QColor(242, 215, 131), 1.7))
                painter.drawLine(QPointF(mast_x, mast_bottom), QPointF(mast_x, mast_top))
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(221, 179, 79))
                painter.drawPolygon(QPolygonF([
                    QPointF(mast_x, mast_top),
                    QPointF(mast_x + 10.0, mast_top + 3.8),
                    QPointF(mast_x, mast_top + 7.6),
                ]))

            if self._interacting:
                should_label = not faded and (is_entry or selected or focused or flagged)
            else:
                should_label = not faded and (is_entry or selected or focused or flagged or hovered or r >= 10.8)
            if should_label:
                label = self._cached_label(item.node_id, is_entry)
                label_rect = QRectF(
                    item.point.x() + r + 7.0,
                    item.point.y() - label.height * 0.62,
                    label.width + 14.0,
                    label.height + 6.0,
                )
                painter.setPen(QPen(QColor(66, 91, 113, 155), 1.0))
                painter.setBrush(QColor(5, 14, 24, 218))
                painter.drawRoundedRect(label_rect, 6.0, 6.0)
                painter.setPen(QColor(245, 249, 252) if not is_entry else QColor(246, 216, 132))
                painter.drawStaticText(
                    QPointF(label_rect.left() + 7.0, label_rect.top() + 3.0),
                    label.static_text,
                )

    def _sphere_sprite(
        self,
        kind: str,
        radius: float,
        faded: bool,
        emphasized: bool,
    ) -> tuple[QPixmap, float]:
        # Half-pixel buckets preserve the Pystellation Night visual scale while bounding cache size.
        radius_key = max(8, int(round(radius * 2.0)))
        cached_radius = radius_key / 2.0
        key = (kind, radius_key, faded, emphasized)
        cached = self._sphere_cache.get(key)
        if cached is not None:
            return cached, cached_radius

        padding = 2
        side = int(math.ceil(cached_radius * 2.0)) + padding * 2 + 1
        pixmap = QPixmap(side, side)
        pixmap.fill(Qt.transparent)
        p = QPainter(pixmap)
        p.setRenderHint(QPainter.Antialiasing, True)
        centre = QPointF(side / 2.0, side / 2.0)
        base = self._node_color(kind)
        alpha = 55 if faded else 255
        base.setAlpha(alpha)

        sphere = QRadialGradient(
            QPointF(centre.x() - cached_radius * 0.32, centre.y() - cached_radius * 0.38),
            cached_radius * 1.55,
        )
        light = QColor(base).lighter(145)
        dark = QColor(base).darker(150)
        light.setAlpha(alpha)
        dark.setAlpha(alpha)
        sphere.setColorAt(0.0, light)
        sphere.setColorAt(0.56, base)
        sphere.setColorAt(1.0, dark)

        rim = QColor(108, 190, 244, 245) if emphasized else QColor(225, 236, 244, 35 if faded else 150)
        p.setPen(QPen(rim, 2.2 if emphasized else 1.4))
        p.setBrush(QBrush(sphere))
        p.drawEllipse(centre, cached_radius, cached_radius)
        p.end()
        self._sphere_cache[key] = pixmap
        return pixmap, cached_radius

    def _cached_label(self, node_id: str, is_entry: bool) -> CachedLabel:
        key = (node_id, is_entry)
        cached = self._label_cache.get(key)
        if cached is not None:
            return cached

        font = QFont(self.font())
        font.setWeight(QFont.Medium)
        metrics = QFontMetrics(font)
        node = self.network.nodes[node_id]
        prefix = "ENTRY · " if is_entry else ""
        text = metrics.elidedText(prefix + node.label, Qt.ElideRight, 220)
        static_text = QStaticText(text)
        static_text.setTextFormat(Qt.PlainText)
        static_text.prepare(QTransform(), font)
        size = static_text.size()
        cached = CachedLabel(
            static_text=static_text,
            width=max(float(metrics.horizontalAdvance(text)), size.width()),
            height=max(float(metrics.height()), size.height()),
            ascent=float(metrics.ascent()),
        )
        self._label_cache[key] = cached
        return cached

    def _node_color(self, kind: str) -> QColor:
        return QColor(*NODE_COLORS.get(kind, (132, 142, 158)))

    @staticmethod
    def _edge_color(kind: str) -> QColor:
        return QColor(*EDGE_COLORS.get(kind, (140, 157, 174)))

    def _begin_interaction(self) -> None:
        if not self._interacting:
            self._interacting = True
            self.update()
        self._quality_timer.start()

    def _restore_full_quality(self) -> None:
        if self._drag_start is not None or self._touch_in_progress or self._native_gesture_active:
            self._quality_timer.start()
            return
        if self._interacting:
            self._interacting = False
            self.update()


    def event(self, event) -> bool:  # noqa: A003
        if event.type() in {QEvent.TouchBegin, QEvent.TouchUpdate, QEvent.TouchEnd, QEvent.TouchCancel}:
            return self._handle_touch_event(event)
        if event.type() == QEvent.NativeGesture:
            return self._handle_native_gesture(event)
        return super().event(event)

    def _zoom_around(self, point: QPointF, factor: float) -> None:
        factor = max(0.72, min(1.38, float(factor)))
        if abs(factor - 1.0) <= 0.0001:
            return
        centre = QPointF(self.width() / 2.0, self.height() / 2.0)
        offset = point - centre
        self.pan = QPointF(
            factor * self.pan.x() + (1.0 - factor) * offset.x(),
            factor * self.pan.y() + (1.0 - factor) * offset.y(),
        )
        self.zoom = max(0.18, min(6.0, self.zoom * factor))

    def _handle_native_gesture(self, event) -> bool:
        # Qt exposes precision-touchpad pinch/pan as native gestures on
        # supporting platforms. We intentionally keep these separate from
        # touchscreen events and mouse-wheel behavior.
        gesture_name = getattr(event.gestureType(), "name", str(event.gestureType())).lower()
        if "begin" in gesture_name:
            self._native_gesture_active = True
            self._begin_interaction()
        elif "end" in gesture_name:
            self._native_gesture_active = False
            if self._interacting:
                self._quality_timer.start(70)
        elif "pan" in gesture_name:
            self._begin_interaction()
            delta = event.delta()
            self.pan += QPointF(delta.x(), delta.y())
            self.update()
        elif "zoom" in gesture_name and "smart" not in gesture_name:
            self._begin_interaction()
            factor = max(0.75, min(1.33, 1.0 + float(event.value())))
            self._zoom_around(event.position(), factor)
            self.update()
        elif "smartzoom" in gesture_name or "smart_zoom" in gesture_name:
            self.fit_view()
        else:
            return False
        event.accept()
        return True

    @staticmethod
    def _touch_geometry(points) -> tuple[QPointF, float]:
        if not points:
            return QPointF(), 0.0
        positions = [point.position() for point in points]
        cx = sum(point.x() for point in positions) / len(positions)
        cy = sum(point.y() for point in positions) / len(positions)
        centroid = QPointF(cx, cy)
        if len(positions) < 2:
            return centroid, 0.0
        dx = positions[1].x() - positions[0].x()
        dy = positions[1].y() - positions[0].y()
        return centroid, math.hypot(dx, dy)

    def _touch_movement_from_start(self, points) -> float:
        if not self._touch_start_positions:
            return 0.0
        maximum = 0.0
        for index, point in enumerate(points):
            if index >= len(self._touch_start_positions):
                break
            start = self._touch_start_positions[index]
            pos = point.position()
            maximum = max(maximum, math.hypot(pos.x() - start.x(), pos.y() - start.y()))
        return maximum

    def _handle_touch_event(self, event) -> bool:
        points = list(event.points())
        event_type = event.type()

        if not self._touch_seen:
            self._touch_seen = True
            self.touchModeDetected.emit()

        if event_type == QEvent.TouchBegin:
            self.setFocus()
            self._touch_in_progress = True
            self._touch_started_at = time.monotonic()
            self._touch_start_positions = [point.position() for point in points]
            self._touch_max_points = len(points)
            self._touch_max_movement = 0.0
            self._touch_long_press_fired = False
            centroid, distance = self._touch_geometry(points)
            self._touch_last_centroid = centroid
            self._touch_last_distance = distance
            self._touch_start_hit = self._hit_test(centroid) if len(points) == 1 else None
            if self._touch_start_hit:
                self._touch_long_press_timer.start()
            event.accept()
            return True

        if event_type == QEvent.TouchUpdate:
            self._touch_max_points = max(self._touch_max_points, len(points))
            movement = self._touch_movement_from_start(points)
            self._touch_max_movement = max(self._touch_max_movement, movement)
            if len(points) != 1 or self._touch_max_movement > 12.0:
                self._touch_long_press_timer.stop()

            centroid, distance = self._touch_geometry(points)
            if len(points) >= 2:
                self._begin_interaction()
                old_centroid = self._touch_last_centroid
                old_distance = self._touch_last_distance
                # When the second finger first lands, establish a fresh two-finger
                # baseline instead of interpreting its arrival as a pan jump.
                if old_centroid is None or old_distance <= 8.0:
                    self._touch_last_centroid = centroid
                    self._touch_last_distance = distance
                else:
                    self._touch_max_movement = max(
                        self._touch_max_movement, abs(distance - old_distance)
                    )
                    factor = 1.0
                    if distance > 8.0:
                        factor = max(0.72, min(1.38, distance / old_distance))

                    # Zoom around the fingers instead of the centre of the canvas.
                    if abs(factor - 1.0) > 0.001:
                        centre = QPointF(self.width() / 2.0, self.height() / 2.0)
                        offset = old_centroid - centre
                        self.pan = QPointF(
                            factor * self.pan.x() + (1.0 - factor) * offset.x(),
                            factor * self.pan.y() + (1.0 - factor) * offset.y(),
                        )
                        self.zoom = max(0.18, min(6.0, self.zoom * factor))

                    # Two-finger translation pans at the same time as pinch zoom.
                    self.pan += centroid - old_centroid
                    self._touch_last_centroid = centroid
                    self._touch_last_distance = distance
                    self.update()
            elif len(points) == 1:
                if self._touch_last_centroid is not None:
                    delta = centroid - self._touch_last_centroid
                else:
                    delta = QPointF()
                self._touch_last_centroid = centroid
                self._touch_last_distance = 0.0
                # One finger orbits only when the gesture began on empty space
                # and the gesture has never become a two-finger camera gesture.
                if (
                    self._touch_max_points == 1
                    and self._touch_start_hit is None
                    and self._touch_max_movement > 3.0
                ):
                    self._begin_interaction()
                    self.yaw += delta.x() * 0.008
                    self.pitch = max(-1.45, min(1.45, self.pitch + delta.y() * 0.008))
                    self.update()

            event.accept()
            return True

        if event_type in {QEvent.TouchEnd, QEvent.TouchCancel}:
            self._touch_long_press_timer.stop()
            now = time.monotonic()
            duration = now - self._touch_started_at
            centroid, _ = self._touch_geometry(points)
            if self._touch_last_centroid is not None:
                centroid = self._touch_last_centroid

            if event_type == QEvent.TouchEnd and not self._touch_long_press_fired:
                if self._touch_max_points <= 1 and self._touch_max_movement <= 14.0 and duration <= 0.65:
                    hit = self._hit_test(centroid)
                    if hit:
                        same_node = hit == self._last_tap_node
                        close = math.hypot(
                            centroid.x() - self._last_tap_pos.x(),
                            centroid.y() - self._last_tap_pos.y(),
                        ) <= 34.0
                        if same_node and close and now - self._last_tap_at <= 0.38:
                            self._last_tap_at = 0.0
                            self._last_tap_node = None
                            self.focus_node(hit)
                        else:
                            self.selected_id = hit
                            self.nodeSelected.emit(hit)
                            self._last_tap_at = now
                            self._last_tap_node = hit
                            self._last_tap_pos = QPointF(centroid)
                            self.update()
                    else:
                        self.selected_id = None
                        self._last_tap_at = now
                        self._last_tap_node = None
                        self._last_tap_pos = QPointF(centroid)
                        self.update()
                elif self._touch_max_points == 2 and self._touch_max_movement <= 18.0 and duration <= 0.42:
                    close = math.hypot(
                        centroid.x() - self._last_two_tap_pos.x(),
                        centroid.y() - self._last_two_tap_pos.y(),
                    ) <= 52.0
                    if close and now - self._last_two_tap_at <= 0.48:
                        self._last_two_tap_at = 0.0
                        self.fit_view()
                    else:
                        self._last_two_tap_at = now
                        self._last_two_tap_pos = QPointF(centroid)

            self._touch_in_progress = False
            self._touch_start_positions = []
            self._touch_last_centroid = None
            self._touch_last_distance = 0.0
            self._touch_max_points = 0
            self._touch_max_movement = 0.0
            self._touch_start_hit = None
            self._touch_long_press_fired = False
            if self._interacting:
                self._quality_timer.start(70)
            event.accept()
            return True

        return False

    def _fire_touch_long_press(self) -> None:
        if not self._touch_start_hit or self._touch_max_movement > 12.0:
            return
        node_id = self._touch_start_hit
        self._touch_long_press_fired = True
        self.selected_id = node_id
        self.nodeLongPressed.emit(node_id)
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self.setFocus()
        self._drag_start = event.position().toPoint()
        self._drag_button = event.button()
        hit = self._hit_test(event.position())
        self._drag_started_on_node = bool(hit)
        if event.button() == Qt.LeftButton and hit:
            self.selected_id = hit
            self.nodeSelected.emit(hit)
            self.update()
        elif event.button() in (Qt.MiddleButton, Qt.RightButton) or (
            event.button() == Qt.LeftButton and not hit
        ):
            self._begin_interaction()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._drag_start is None:
            hit = self._hit_test(event.position())
            if hit != self._hover_id:
                self._hover_id = hit
                if hit:
                    self.setCursor(Qt.PointingHandCursor)
                else:
                    self.unsetCursor()
                self.update()
            return

        pos = event.position().toPoint()
        delta = pos - self._drag_start
        self._drag_start = pos
        if self._drag_button == Qt.LeftButton:
            # Rotate only when the drag started away from a node.
            if not self._drag_started_on_node:
                self._begin_interaction()
                self.yaw += delta.x() * 0.008
                self.pitch = max(-1.45, min(1.45, self.pitch + delta.y() * 0.008))
                self.update()
        elif self._drag_button in (Qt.MiddleButton, Qt.RightButton):
            self._begin_interaction()
            self.pan += QPointF(delta.x(), delta.y())
            self.update()

    def leaveEvent(self, event) -> None:  # noqa: N802
        if self._hover_id is not None:
            self._hover_id = None
            self.unsetCursor()
            self.update()
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        self._drag_start = None
        self._drag_button = Qt.NoButton
        self._drag_started_on_node = False
        if self._interacting:
            self._quality_timer.start(70)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        hit = self._hit_test(event.position())
        if hit:
            self.focus_node(hit)

    def wheelEvent(self, event) -> None:  # noqa: N802
        pixel = event.pixelDelta()
        angle = event.angleDelta()
        control = bool(event.modifiers() & Qt.ControlModifier)
        device = event.device()
        device_type = getattr(device.type(), "name", "").lower() if device is not None else ""
        is_touchpad = "touchpad" in device_type
        intent = wheel_intent(pixel.x(), pixel.y(), angle.y(), control, is_touchpad)
        if intent == "pan":
            # High-resolution pixel deltas are precision-touchpad scrolling.
            # Let the content follow the two-finger motion rather than zooming.
            self._begin_interaction()
            if pixel.x() or pixel.y():
                self.pan += QPointF(pixel.x(), pixel.y())
            else:
                # Some Linux/Wayland touchpads expose only angle deltas. Scale
                # those into a comfortable pixel-like pan instead of zooming.
                self.pan += QPointF(angle.x() / 4.0, angle.y() / 4.0)
            self._quality_timer.start(90)
            self.update()
            event.accept()
            return
        if intent == "zoom":
            self._begin_interaction()
            if pixel.x() or pixel.y():
                factor = trackpad_zoom_factor(pixel.y())
            else:
                factor = mouse_wheel_zoom_factor(angle.y())
            self._zoom_around(event.position(), factor)
            self._quality_timer.start(110)
            self.update()
            event.accept()
            return
        event.ignore()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key_F and event.modifiers() == Qt.NoModifier:
            if self.selected_id:
                self.toggle_flag(self.selected_id)
                event.accept()
                return
        if event.key() == Qt.Key_Escape:
            if self.focus_id:
                self.focusBackRequested.emit()
            else:
                self.reset_view()
            event.accept()
            return
        super().keyPressEvent(event)

    def resizeEvent(self, event) -> None:  # noqa: N802
        self._background_cache = None
        super().resizeEvent(event)

    def changeEvent(self, event) -> None:  # noqa: N802
        if event.type() in {QEvent.FontChange, QEvent.ApplicationFontChange}:
            self._label_cache.clear()
        super().changeEvent(event)

    def _hit_test(self, point: QPointF) -> str | None:
        hits = []
        for item in self._projected.values():
            dx = point.x() - item.point.x()
            dy = point.y() - item.point.y()
            if dx * dx + dy * dy <= (item.radius + 5) ** 2:
                hits.append(item)
        if not hits:
            return None
        return min(hits, key=lambda item: item.depth).node_id
