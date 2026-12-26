"""Render one chassis from its viewer model, for the landing page.

Every image shares one orthographic frame, so chassis appear at the same scale
and stand on the same baseline, and one image pixel is 1/PIXELS_PER_MM mm of
the projected view. `project` gives the frame position of any CAD point.
"""
import json
import sys
from pathlib import Path

import numpy as np

TOWARD_VIEWER = np.array((-.62, -1, .62)) / np.linalg.norm((-.62, -1, .62))
RIGHT = np.cross((0, 0, 1), TOWARD_VIEWER); RIGHT /= np.linalg.norm(RIGHT)
UP = np.cross(TOWARD_VIEWER, RIGHT)
FRAME = (-275, -10, 405, 705)  # left, bottom, right, top in projected mm; holds the module on its case
PIXELS_PER_MM = 1.6
GPU_COLOR = '#ff7a1f'
# The lid would hide the cards; cable and hose routes are provisional envelopes.
HIDDEN = ('lid', 'lid_screws', 'lid_guides', 'gasket', 'power', 'mcio', 'hoses')


def project(x, y, z):
    """Frame position of a CAD point: mm right of the left edge, mm below the top edge."""
    point = np.array((x, y, z))
    return float(point @ RIGHT) - FRAME[0], FRAME[3] - float(point @ UP)


def render(rows, target):
    from PIL import Image
    from vtkmodules.all import (vtkActor, vtkCellArray, vtkFeatureEdges, vtkLight, vtkPoints, vtkPolyData, vtkPolyDataMapper,
                                vtkPolyDataNormals, vtkRenderer, vtkRenderWindow, vtkWindowToImageFilter)
    from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy

    scene = vtkRenderer(); scene.SetBackground(1, 1, 1); scene.SetBackgroundAlpha(0)

    def add(source, color, edges=False, opacity=1.):
        mapper = vtkPolyDataMapper(); mapper.SetInputConnection(source.GetOutputPort()); mapper.ScalarVisibilityOff()
        actor = vtkActor(); actor.SetMapper(mapper); look = actor.GetProperty()
        look.SetColor(*(int(color[i:i+2], 16)/255 for i in (1, 3, 5))); look.SetOpacity(opacity)
        if edges:
            mapper.SetResolveCoincidentTopologyToPolygonOffset(); look.LightingOff(); look.SetLineWidth(2.2)
        else:
            look.SetAmbient(.34); look.SetDiffuse(.86); look.SetSpecular(.1); look.SetSpecularPower(20)
        scene.AddActor(actor)

    for part in rows:
        if part['group'] in HIDDEN:
            continue
        points = np.array(part['v'], float).reshape(-1, 3); faces = np.array(part['f'], np.int64)
        mesh = vtkPolyData(); vertices = vtkPoints(); vertices.SetData(numpy_to_vtk(points, deep=1)); mesh.SetPoints(vertices)
        cells = vtkCellArray(); cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0, len(faces)+1, 3), deep=1), numpy_to_vtkIdTypeArray(faces, deep=1)); mesh.SetPolys(cells)
        purchased_case = part['group'] == 'oem_reference'
        smooth = vtkPolyDataNormals(); smooth.SetInputData(mesh); smooth.SetFeatureAngle(30); smooth.ConsistencyOff()
        add(smooth, GPU_COLOR if part['group'] == 'gpus' else '#ffffff' if purchased_case else part['color'], opacity=.14 if purchased_case else 1.)
        if len(faces) < 60000:  # perforated sheet reads better without an outline around every hole
            edges = vtkFeatureEdges(); edges.SetInputData(mesh); edges.SetFeatureAngle(30); edges.ColoringOff()
            edges.BoundaryEdgesOff(); edges.NonManifoldEdgesOff(); edges.ManifoldEdgesOff()
            add(edges, '#ffffff' if purchased_case else '#1b2433', edges=True)
    for direction, strength in (((-.9, -.6, 1.4), .8), ((1, -.9, .5), .55)):
        light = vtkLight(); light.SetLightTypeToSceneLight(); light.SetPosition(*(1000*np.array(direction))); light.SetIntensity(strength); scene.AddLight(light)
    left, bottom, right, top = FRAME
    camera = scene.GetActiveCamera(); camera.ParallelProjectionOn(); camera.SetParallelScale((top-bottom)/2)
    center = RIGHT*(left+right)/2 + UP*(bottom+top)/2
    camera.SetFocalPoint(*center); camera.SetPosition(*(center+3000*TOWARD_VIEWER)); camera.SetViewUp(*UP); camera.SetClippingRange(10, 8000)
    size = round((right-left)*PIXELS_PER_MM), round((top-bottom)*PIXELS_PER_MM)
    window = vtkRenderWindow(); window.SetOffScreenRendering(1); window.SetAlphaBitPlanes(1); window.SetMultiSamples(0)
    window.SetSize(2*size[0], 2*size[1]); window.AddRenderer(scene); window.Render()
    grab = vtkWindowToImageFilter(); grab.SetInput(window); grab.SetInputBufferTypeToRGBA(); grab.ReadFrontBufferOff(); grab.Update()
    image = grab.GetOutput(); width, height, _ = image.GetDimensions()
    pixels = vtk_to_numpy(image.GetPointData().GetScalars()).reshape(height, width, 4)[::-1]
    Image.fromarray(pixels.copy(), 'RGBA').resize(size, Image.LANCZOS).save(target, quality=82, method=6)


if __name__ == '__main__':
    model, target = Path(sys.argv[1]), Path(sys.argv[2])
    render(json.JSONDecoder().raw_decode(model.read_text().removeprefix('window.chassisModel='))[0], target)
