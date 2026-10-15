"""Shape validity checks that reuse results for identical large shapes.

`BRepCheck_Analyzer` takes about a minute on the 18,840-face stock hex mesh,
and every variant of a chassis family builds the same mesh. A shape with at
least LARGE_SHAPE_FACES faces is identified by the SHA-256 of its BREP text,
which records every coordinate and tolerance at full double precision,
together with the OCCT version. Shapes with identical keys get the same
result. Results stay in memory for the process. When the GPU_CHASSIS_CACHE
environment variable names a directory, they are also stored there for other
processes, and concurrent processes wait for one check of a shared shape.
A large shape runs the same `BRepCheck_Analyzer` checks as `isValid()` in
the analyzer's parallel mode. Smaller shapes are always checked directly.

A shape read back from BREP can differ from the shape that was written by an
ulp in some direction vectors, so it has a different key and is checked
separately; the cache never treats the two as the same shape.
"""
import hashlib
import io
import json
import os
from pathlib import Path

LARGE_SHAPE_FACES = 1000
_RESULTS = {}


def _kernel():
    from importlib import metadata
    for name in ('cadquery-ocp', 'cadquery-ocp-proxy', 'OCP'):
        try:return name+' '+metadata.version(name)
        except metadata.PackageNotFoundError:continue
    return 'unknown'


def _face_count(shape):
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp
    from OCP.TopTools import TopTools_IndexedMapOfShape
    faces = TopTools_IndexedMapOfShape(); TopExp.MapShapes_s(shape.wrapped, TopAbs_FACE, faces)
    return faces.Extent()


def is_valid(shape):
    """Same result as `shape.isValid()`."""
    faces = _face_count(shape)
    if faces < LARGE_SHAPE_FACES:return shape.isValid()
    buf = io.BytesIO(); shape.exportBrep(buf)
    key = hashlib.sha256(_kernel().encode()+b'\0'+buf.getvalue()).hexdigest()
    if key not in _RESULTS:
        folder = os.environ.get('GPU_CHASSIS_CACHE')
        _RESULTS[key] = _stored(Path(folder)/'shape-validity', key, shape, faces) if folder else _check(shape)
    return _RESULTS[key]


def _check(shape):
    """The analyzer behind `shape.isValid()`, checking sub-shapes on several threads."""
    from OCP.BRepCheck import BRepCheck_Analyzer
    return BRepCheck_Analyzer(shape.wrapped, True, True).IsValid()


def _stored(folder, key, shape, faces):
    import fcntl
    folder.mkdir(parents=True, exist_ok=True)
    path = folder/(key+'.json')
    with open(folder/(key+'.lock'), 'w') as lock:
        # Variants of one family build the same mesh at about the same time.
        fcntl.flock(lock, fcntl.LOCK_EX)
        if path.exists():return json.loads(path.read_text())['valid']
        valid = _check(shape)
        temporary = folder/f'{key}.{os.getpid()}.tmp'
        temporary.write_text(json.dumps(dict(valid=valid, faces=faces)))
        os.replace(temporary, path)
        return valid
