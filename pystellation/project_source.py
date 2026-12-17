from __future__ import annotations

import stat
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


MAX_ARCHIVE_FILES = 10_000
MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
MAX_COMPRESSION_RATIO = 250.0


class ProjectSourceError(ValueError):
    pass


@dataclass(slots=True)
class PreparedProject:
    input_path: Path
    root: Path
    display_name: str
    _temporary: tempfile.TemporaryDirectory[str] | None = None

    def cleanup(self) -> None:
        if self._temporary is not None:
            self._temporary.cleanup()
            self._temporary = None


def prepare_project(path: Path) -> PreparedProject:
    path = path.expanduser().resolve()
    if path.is_dir():
        return PreparedProject(path, path, path.name)
    if path.is_file() and path.suffix.lower() == '.zip':
        return _prepare_zip(path)
    raise ProjectSourceError('Drop a Python project folder or a .zip archive.')


def _prepare_zip(path: Path) -> PreparedProject:
    temp = tempfile.TemporaryDirectory(prefix='pystellation-')
    target = Path(temp.name)
    try:
        with zipfile.ZipFile(path) as archive:
            members = archive.infolist()
            if len(members) > MAX_ARCHIVE_FILES:
                raise ProjectSourceError(f'Archive contains too many entries ({len(members):,}).')
            total = sum(info.file_size for info in members)
            if total > MAX_ARCHIVE_BYTES:
                raise ProjectSourceError('Archive is too large to analyse safely.')
            for info in members:
                _validate_member(info)
                if not info.is_dir() and info.compress_size > 0:
                    ratio = info.file_size / info.compress_size
                    if ratio > MAX_COMPRESSION_RATIO and info.file_size > 1_000_000:
                        raise ProjectSourceError(f'Suspicious compression ratio in {info.filename!r}.')
            for info in members:
                relative = PurePosixPath(info.filename)
                out = target.joinpath(*relative.parts)
                if info.is_dir():
                    out.mkdir(parents=True, exist_ok=True)
                    continue
                out.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as source, out.open('wb') as dest:
                    while True:
                        chunk = source.read(1024 * 1024)
                        if not chunk:
                            break
                        dest.write(chunk)
        root = _detect_root(target)
        if not any(root.rglob('*.py')):
            raise ProjectSourceError('Archive does not contain Python source files.')
        return PreparedProject(path, root, path.name, temp)
    except Exception:
        temp.cleanup()
        raise


def _validate_member(info: zipfile.ZipInfo) -> None:
    name = info.filename.replace('\\', '/')
    relative = PurePosixPath(name)
    if not name or name.startswith('/') or relative.is_absolute() or '..' in relative.parts:
        raise ProjectSourceError(f'Unsafe archive path: {info.filename!r}')
    if relative.parts and ':' in relative.parts[0]:
        raise ProjectSourceError(f'Unsafe archive path: {info.filename!r}')
    mode = (info.external_attr >> 16) & 0xFFFF
    if mode:
        kind = stat.S_IFMT(mode)
        if kind not in (0, stat.S_IFREG, stat.S_IFDIR):
            raise ProjectSourceError(f'Archive contains unsupported special entry: {info.filename!r}')


def _detect_root(extracted: Path) -> Path:
    visible = [p for p in extracted.iterdir() if p.name not in {'__MACOSX'} and not p.name.startswith('.')]
    if len(visible) == 1 and visible[0].is_dir():
        child = visible[0]
        if any(child.rglob('*.py')):
            return child
    return extracted
