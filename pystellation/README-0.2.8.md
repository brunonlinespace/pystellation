# Pyratlas 0.2.8

Current release: **0.2.8**

**Python Source Visualiser**

Pyratlas is a clean-sheet, read-only 3D source-network visualiser for Python projects. It statically parses Python source with `ast`; target code is never imported or executed.


## 0.2.8 workspace hierarchy and mode shortcuts

- Keeps the first top bar unchanged as the sole full-width control row. The Project sidebar now begins immediately below it and occupies the complete remaining window height on either the left or right.
- Moves **Files / Connections / Focus / Flow** to the second row on the network side, above the 3D scene.
- Moves **Direction / Depth / Calls / Imports / Contains / Inherits** to a stable network-control row below the 3D scene; existing per-mode enable/disable behaviour is unchanged.
- Adds **Ctrl+1 = Files**, **Ctrl+2 = Connections**, **Ctrl+3 = Focus**, **Ctrl+4 = Flow**, using the same mode-switching path as the visible controls.
- Reorders the Pyratlas menu so **Details on selection** is first, followed by a separator, then Project sidebar controls.
- Standardises the visible top-bar, viewing-mode, search and combo-box controls at **32 px** and prevents touch/pressed/checked states from changing their geometry.
- The 0.2.7 picker implementation is unchanged. Analysis, network semantics, renderer, tree behaviour, flags, Details behaviour, touchpad and touchscreen network interaction are otherwise unchanged.

## 0.2.7 Pythoine compliance migration

- Canonical public launcher is now root `main.py`; `python main.py --version` and `python -S main.py --version` report the manifest-authoritative release without importing PySide6.
- The Python package now lives directly at root `pyratlas/`; the former `src/` wrapper and root `run.py` are removed.
- Regression tests are retained under `pyratlas/tests/` so the issued archive has one immediate application directory and remains directly testable from a fresh extraction.
- Adds authoritative root `suite-pythoine-component.json`, root GPLv3 `LICENSE`, `requirements.txt`, and package-local `SOURCE_MANIFEST.sha256`.
- The approved Pyratlas logo is unchanged.
- Picker behaviour and Pyratlas Night theme behaviour are intentionally unchanged from 0.2.6; appearance-boundary work is reserved for the next corrective.

## 0.2.6 non-picker 0.2.3 corrections restored

- Restores the 0.2.3 precision-touchpad interaction model that was accidentally lost when 0.2.5 was rebuilt from the 2.0.9 source state.
- **Two-finger touchpad scroll pans** the 3D network instead of zooming; **pinch/native zoom gestures zoom** around the gesture position; ordinary mouse-wheel input still zooms.
- Restores native Qt precision-touchpad pan/zoom gesture handling plus the Linux/Wayland angle-delta touchpad fallback.
- Restores the subtler active Files / Connections / Focus / Flow treatment: dark navy surface, gold text and a thin gold lower accent instead of a solid gold block.
- Restores touchpad-specific interaction/help wording.
- The 0.2.5 project picker implementation is intentionally preserved unchanged; no picker/dialog change is part of this release.
- Project-tree styling, Details auto-hide, bubble flags, touchscreen handling, renderer caches and analysis/network behaviour remain as in 0.2.5.

## 0.2.5 picker rollback corrective

- Built from the 2.0.9 source state, preserving the Project-tree selection fix, Details auto-hide-on-focus-loss behaviour, bubble flags, touch support and renderer optimisations.
- Reverts only the 2.0.9 file-picker/dialog-theme experiment. **Open** again uses the exact known-working 2.0.8 `QFileDialog.getExistingDirectory(self, ...)` path.
- Removes the 2.0.9 `apply_native_dialog_appearance()` palette/style workaround and its saved native-style state.
- No analyser, network model, exploration mode, ZIP analysis, Project tree, Details, flagging, touch, touchpad or renderer behaviour is otherwise changed.

## 2.0.8 native touch

- The 3D canvas now handles Qt touch events directly rather than depending on mouse-event emulation.
- **Tap a node** selects it; **double-tap** focuses/re-anchors it.
- **One-finger drag on empty canvas** rotates/orbits the network.
- **Pinch** zooms around the fingers rather than around the centre of the window.
- **Two-finger drag** pans, and pan/zoom can happen together in the same gesture.
- **Two-finger double-tap** fits the whole network.
- **Tap empty canvas** clears the visual selection.
- **Long-press a node** selects it and opens the details dialog only when Details on selection is enabled.
- Touch interaction has no inertial spinning. Once touch is detected, Pyratlas enlarges toolbar, mode, filter and Project-tree touch targets while keeping the same control hierarchy.
- The Pyratlas logo remains the app-level menu trigger; the 2.0.7 top/filter/bottom layout is retained unchanged.


## What it shows

Pyratlas has four exploration modes over one analysed source network:

- **Files** — Python files and external modules as a 3D dependency network. Edges are imports.
- **Connections** — files, classes, functions and methods as a 3D source network. Edges are containment, calls and inheritance.
- **Focus** — a depth-limited incoming/outgoing neighbourhood around the selected node.
- **Flow** — a reachability view beginning at the strongest detected entry point, or a node deliberately chosen from the tree/search/network.

Focus and Flow use shared **Direction** (Incoming / Outgoing / Both), **Depth** (1 / 2 / 3 / All), and relationship-type filters for Calls, Imports, Contains and Inherits. Files and Connections expose only the relationship types relevant to those views.

The network is the application. There is no editor, debugger, profiler, refactoring suite, AI assistant, runtime tracing or legacy static Map workspace.



## 2.0.6 renderer performance

- Preserves the Pyratlas Night appearance while moving expensive renderer work out of the per-frame paint path.
- Degree, neighbour and node-metadata lookups are indexed once when the displayed network changes instead of rescanning every relationship for every node on every frame.
- Rotation trigonometry is calculated once per frame, not once per node.
- Background gradients, sphere gradients, label layout and edge pens are cached and reused.
- Off-screen nodes and edges are culled before painting.
- During rotate/pan/zoom, Pyratlas automatically uses a lightweight interaction path: single-pass edges, cached spheres, no radial halos and labels only for entry/selected/focused nodes. Full visual quality returns automatically after movement stops.
- No analyser, network, exploration-mode, ZIP, Project-tree, Details, or visual-style semantics changed.

## 2.0.5 visual design

- Introduces the fixed **Pyratlas Night** visual language: deep midnight/navy surfaces with restrained antique-gold accents derived from the approved pirate identity.
- The full-width top controls are visually grouped without adding an AppMenu: a small Pyratlas brand lockup, gold primary Open action, clearer selected exploration mode, quieter filter row, and consistent rounded controls.
- The Project dock keeps the 2.0.4 left/right full-height geometry, with calmer alternating rows, clearer hover/selection states, and no change to tree behaviour.
- The 3D scene now uses a deep spatial gradient, relationship-aware edge colours, soft interaction emphasis, dimensional sphere rendering, clearer entry/selection/focus rings, and compact label capsules for legibility.
- Hovering a node provides visual emphasis and a pointing cursor only; it does not change selection, focus, Details behaviour, or network semantics.
- Empty-project presentation is simplified to a centred drop/open invitation.
- No analyser, ZIP handling, exploration-mode, relationship, entry-detection, sidebar, or Details functionality changed.

## 2.0.4 top bar and sidebar layout

- Node-detail popups are **optional and off by default**. Enable **Details on selection** from the Pyratlas logo menu when wanted.
- There is no conventional application menu bar; the **Pyratlas logo/name** opens the compact app-level menu.
- The full-width top controls now sit above both the 3D workspace and the **Project** dock. The Project tree can be dragged between the far left and far right and fills the complete remaining height below those controls.
- The 3D network remains the primary workspace; no analysis or exploration-mode semantics changed.

## 2.0.2 exploration modes retained

- **Focus** and **Flow** remain alongside Files and Connections without separate analysis engines.
- Direction, Depth and relationship-type filtering are unchanged.
- Tree selection and search can re-anchor Focus/Flow directly; double-clicking a bubble re-anchors those modes.
- Flow starts from the strongest detected entry point by default, while ambiguous entry detection remains explicit rather than guessed.

## 2.0.1 interaction improvements retained

- Likely entry files are detected conservatively from `pyproject.toml` console scripts, `__main__.py`, `if __name__ == "__main__"`, and conventional `main.py` / `app.py` / `run.py` filenames. The strongest candidate or tied candidates receive an **ENTRY** ring and label.
- Network edges are brighter by default. Selecting or focusing a node strengthens its directly connected edges and fades unrelated edges.
- Drop a Python project **folder or ZIP** directly onto Pyratlas. ZIP archives are safely staged without executing their contents and rescans reopen the original archive.
- Clicking a node selects it. When **Details on selection** is enabled from the Pyratlas menu, selection also opens a small reusable details dialog with path/type, import/call summaries, symbol counts, entry-point evidence, and resolution status where applicable.
- The **Project tree** is built from the exact same analysed nodes as the 3D network. In 2.0.4 it is a left/right outer dock beneath the full-width top controls and fills the complete remaining height; bubble selection synchronises the tree.

## Interaction

- **Open** — choose a Python project folder.
- **Drag and drop** — open a Python project folder or `.zip` archive.
- **Rescan** — reanalyse the same folder or original ZIP.
- **Files / Connections / Focus / Flow** — switch exploration mode from the second workspace row above the 3D network; Ctrl+1 through Ctrl+4 select the same modes.
- **Direction / Depth** — control traversal in Focus and Flow from the bottom network-control row.
- **Calls / Imports / Contains / Inherits** — filter relationship types from the same bottom network-control row; irrelevant controls are disabled per view.
- **Project sidebar** — show/hide it from the Pyratlas logo menu; it begins below the first top bar and fills the complete remaining window height; choose Left/Right there or drag the dock between the far edges.
- **Project tree** — browse project → files → classes/functions/methods; selecting a symbol focuses the matching network node.
- **Mouse: drag background** — rotate in 3D.
- **Mouse wheel** — zoom.
- **Mouse: middle/right drag** — pan.
- **Touchpad: two-finger scroll** — pan.
- **Touchpad: pinch/native zoom gesture** — zoom around the gesture position.
- **Touchpad: click-drag empty canvas** — orbit.
- **Mouse click node** — select it.
- **Touch: one-finger drag on empty canvas** — rotate/orbit.
- **Touch: pinch** — zoom around the fingers.
- **Touch: two-finger drag** — pan; works simultaneously with pinch zoom.
- **Touch: tap node** — select it; **double-tap** focuses it.
- **Touch: two-finger double-tap** — Fit the whole network.
- **Touch: long-press node** — flag/unflag the bubble.
- **F** — flag/unflag the selected bubble.
- **Details on selection** — optional Pyratlas-menu setting; when enabled, node selection opens the details dialog, which hides when focus moves away.
- **Double-click node** — focus; unrelated nodes fade.
- **Esc** — return from focus.
- **Search + Enter** — locate and focus a matching node.
- **Fit / Reset** — restore the network view.

## ZIP safety

Archive entries are checked for path traversal, absolute/drive paths, symlinks and special files. Pyratlas also applies entry-count, expanded-size and suspicious-compression limits before extraction.

## Requirements

- Python 3.11+
- PySide6 6.7+

Run directly from source:

```bash
./pyratlas.sh
```

or:

```bash
python3 main.py
```

Install the declared runtime dependency if needed:

```bash
python3 -m pip install -r requirements.txt
```

## Architecture

```text
Python folder / ZIP
    ↓
safe source preparation
    ↓
AST analyser
    ↓
SourceNetwork
    ↓
Files / Connections / Focus / Flow
    ↓
Deterministic 3D force layout
    ↓
Interactive perspective scene
```

The analyser and network model are GUI-independent. The renderer receives only nodes, edges and 3D positions.

## Focused relationship vocabulary

- file → file/external module: `imports`
- file/class → contained symbol: `contains`
- class → class: `inherits`
- function/method → function/method or unresolved target: `calls`

No target source is executed.
