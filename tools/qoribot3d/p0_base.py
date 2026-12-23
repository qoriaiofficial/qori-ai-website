"""Paso 0: lee la malla base (.glb), pone Z hacia arriba, el frente hacia -Y y la centra."""
import numpy as np, trimesh, os
os.makedirs('v', exist_ok=True)
m = trimesh.load(os.environ['QB_BASE'], force='mesh')
np.savez('base2.npz', V=np.c_[m.vertices[:, 0] + .018, -m.vertices[:, 2], m.vertices[:, 1]], F=m.faces)
