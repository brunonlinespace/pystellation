from __future__ import annotations

from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import QDialog, QFormLayout, QLabel, QVBoxLayout

from .model import Node, SourceNetwork


class NodeDetailsDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName('NodeDetailsDialog')
        self.setWindowTitle('Node details')
        self.setModal(False)
        self.resize(410, 280)
        self._title = QLabel()
        font = self._title.font()
        font.setBold(True)
        font.setPointSize(font.pointSize() + 2)
        self._title.setFont(font)
        self._title.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self._form = QFormLayout()
        layout = QVBoxLayout(self)
        layout.addWidget(self._title)
        layout.addLayout(self._form)

    def show_node(self, node: Node, network: SourceNetwork) -> None:
        self._title.setText(node.label)
        while self._form.rowCount():
            self._form.removeRow(0)

        incoming = [e for e in network.edges if e.target == node.id]
        outgoing = [e for e in network.edges if e.source == node.id]
        rows: list[tuple[str, str]] = [('Type', node.kind.title())]
        if node.path:
            rows.append(('Path', node.path + (f':{node.line}' if node.line else '')))
        if node.qualname and node.qualname != node.path:
            rows.append(('Qualified name', node.qualname))

        if node.kind == 'file':
            imports = [e for e in outgoing if e.kind == 'imports']
            imported_by = [e for e in incoming if e.kind == 'imports']
            local_out = sum(
                1 for e in imports
                if network.nodes.get(e.target) and network.nodes[e.target].kind == 'file'
            )
            external_out = sum(
                1 for e in imports
                if network.nodes.get(e.target) and network.nodes[e.target].external
            )
            direct = [e for e in outgoing if e.kind == 'contains']
            classes = sum(
                1 for e in direct
                if network.nodes.get(e.target) and network.nodes[e.target].kind == 'class'
            )
            functions = sum(
                1 for e in direct
                if network.nodes.get(e.target) and network.nodes[e.target].kind == 'function'
            )
            rows.extend([
                ('Imports', f'{local_out} local · {external_out} external'),
                ('Imported by', str(len(imported_by))),
                ('Classes', str(classes)),
                ('Functions', str(functions)),
            ])
        elif node.kind == 'class':
            methods = [
                e for e in outgoing
                if e.kind == 'contains' and network.nodes.get(e.target)
                and network.nodes[e.target].kind == 'method'
            ]
            inherits = [e for e in outgoing if e.kind == 'inherits']
            rows.append(('Methods', str(len(methods))))
            if inherits:
                rows.append(('Inherits', self._edge_targets(inherits, network)))
        elif node.kind in {'function', 'method'}:
            calls = [e for e in outgoing if e.kind == 'calls']
            called_by = [e for e in incoming if e.kind == 'calls']
            rows.append(('Calls', self._edge_targets(calls, network) if calls else '0'))
            rows.append(('Called by', self._edge_sources(called_by, network) if called_by else '0'))
        else:
            rows.extend([
                ('Incoming', str(len(incoming))),
                ('Outgoing', str(len(outgoing))),
            ])

        meta = node.meta()
        if meta.get('entry_primary') == 'yes':
            rows.append(('Entry point', 'Likely entry'))
        elif meta.get('entry_score') and meta.get('entry_score') != '0':
            rows.append(('Entry point', 'Possible entry'))
        if meta.get('entry_reason'):
            rows.append(('Evidence', meta['entry_reason']))
        if node.external:
            rows.append(('Status', 'External'))
        elif node.unresolved:
            rows.append(('Status', 'Unresolved'))

        for name, value in rows:
            label = QLabel(value)
            label.setWordWrap(True)
            label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            self._form.addRow(name, label)
        self.adjustSize()
        self.show()
        self.raise_()
        self.activateWindow()


    def event(self, event) -> bool:
        if event.type() == QEvent.WindowDeactivate and self.isVisible():
            self.hide()
        return super().event(event)

    @staticmethod
    def _edge_targets(edges, network: SourceNetwork) -> str:
        labels = [network.nodes[e.target].label for e in edges if e.target in network.nodes]
        return NodeDetailsDialog._compact(labels)

    @staticmethod
    def _edge_sources(edges, network: SourceNetwork) -> str:
        labels = [network.nodes[e.source].label for e in edges if e.source in network.nodes]
        return NodeDetailsDialog._compact(labels)

    @staticmethod
    def _compact(labels: list[str], limit: int = 6) -> str:
        if not labels:
            return '0'
        unique = sorted(set(labels), key=str.lower)
        if len(unique) <= limit:
            return ', '.join(unique)
        return ', '.join(unique[:limit]) + f' +{len(unique) - limit} more'
