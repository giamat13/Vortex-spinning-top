"""Renders for the MakerWorld page (store/): shaded views of the dreidel variants and a close-up of the letters."""
import json, numpy as np, trimesh
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import design, dreidel

def shot(mesh, ax, elev, azim, zoom=None, center=(0, 0, 0)):
    """Painter's-algorithm render in the use frame (tip down). Viewer at azimuth/elevation, light from the viewer's upper left."""
    a, e = np.radians(azim), np.radians(elev)
    d = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.array([-np.sin(a), np.cos(a), 0]); up = np.cross(d, right)
    tri = mesh.vertices[mesh.faces]; n = mesh.face_normals
    vis = np.flatnonzero(n @ d > 0.02)
    order = vis[np.argsort((tri[vis] @ d).mean(1))]                      # far to near
    sh = np.clip(n[order] @ (d + 0.6 * up - 0.5 * right) / 1.5, 0, 1) * 0.7 + 0.3
    base = np.where((order >= len(mesh.faces) - NLET)[:, None], [1.0, 0.65, 0.1], [0.25, 0.7, 1.0])
    col = np.clip(base * sh[:, None] * 1.1, 0, 1)
    xy = np.stack([tri[order] @ right, tri[order] @ up], -1)
    ax.add_collection(PolyCollection(xy, facecolors=col, edgecolors=col, linewidths=0.2))
    ax.set_aspect('equal'); ax.axis('off')
    if zoom:
        c = np.array([center @ right, center @ up]); ax.set_xlim(c[0] - zoom, c[0] + zoom); ax.set_ylim(c[1] - zoom, c[1] + zoom)
    else: ax.autoscale_view()

props = json.load(open('vortex_V2_props.json'))
P = {k: dreidel.revolve(v) for k, v in dreidel.split_parts(design.profile(props['genome'])).items()}
for name, word in dreidel.WORDS.items():
    rim, letters, _ = dreidel.engrave(P['rim'], word)
    mesh = trimesh.util.concatenate([P['stem'], P['disc'], rim])
    mesh = trimesh.util.concatenate([mesh, letters]); NLET = len(letters.faces)
    fig, axs = plt.subplots(1, 2, figsize=(14, 7), facecolor='#101820', gridspec_kw=dict(width_ratios=[1.3, 1]))
    shot(mesh, axs[0], 30, 20)
    shot(mesh, axs[1], 0, 0, zoom=5, center=np.array([31, 0, dreidel.Z0]))       # letter 1 (nun) straight on
    fig.subplots_adjust(0, 0, 1, 1, wspace=0)
    fig.savefig(f'store/{name}_render.png', dpi=110, facecolor=fig.get_facecolor()); plt.close(fig)
    # the four letters, one per side
    fig, axs = plt.subplots(1, 4, figsize=(16, 4), facecolor='#101820')
    for k in range(4): shot(mesh, axs[k], 0, -90 * k, zoom=3.2, center=np.array([31 * np.cos(-np.pi / 2 * k), 31 * np.sin(-np.pi / 2 * k), dreidel.Z0]))
    fig.subplots_adjust(0, 0, 1, 1, wspace=0); fig.savefig(f'store/{name}_letters.png', dpi=100, facecolor=fig.get_facecolor()); plt.close(fig)
    print(name)

xy = np.array(design.profile(props['genome']).exterior.coords)
fig, ax = plt.subplots(figsize=(12, 6), facecolor='#101820')
for sx in (1, -1): ax.fill(sx * xy[:, 0], xy[:, 1], color='#40b3ff', lw=0)
ax.set_aspect('equal'); ax.axis('off'); ax.set_title('Vortex V2, cross-section (61.9 x 29.2 mm)', color='white')
fig.savefig('store/cross_section.png', dpi=110, facecolor=fig.get_facecolor())
