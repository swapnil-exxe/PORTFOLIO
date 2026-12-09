"""
Generate an optimized, self-contained GLB 2.0 3D character bust at:
  web/public/models/me.glb

Satisfies the sen-3d-resume model contract:
- Camera node + `CameraAction` 24fps animation clip:
    frame 0     -> Hero (focus-0)
    frame 50*k  -> k-th timeline node (focus-1..focus-5)
    last frame  -> Works (focus-works)
- Focus empty nodes: `focus-0`, `focus-1`..`focus-5`, `focus-works`
- Lowercase `eye` meshes (`eye_l`, `eye_r`) for cursor tracking
- Sculpted expressive bust with tousled dark hair locks, thick eyebrows,
  asymmetrical worried grimace with visible teeth, and 9 die-cut face stickers.
"""

import io
import json
import math
import os
import struct
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT_PATH = os.path.join(os.path.dirname(__file__), "..", "public", "models", "me.glb")
FPS = 24
FRAMES_PER_NODE = 50
NUM_NODES = 5
TOTAL_FRAMES = (NUM_NODES + 1) * FRAMES_PER_NODE + 50  # 350 frames


def make_face_texture(size=1024) -> bytes:
    """1024x1024 warm tan skin texture with subtle facial shading and 9 die-cut stickers."""
    # Warm tan skin base matching reference
    base_rgb = (212, 148, 112)
    img = Image.new("RGBA", (size, size), (*base_rgb, 255))

    # Subtle cheek warmth, nose blush, and under-eye shadow
    shade = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shade)
    # Cheeks
    sdraw.ellipse([int(size * 0.30), int(size * 0.49), int(size * 0.44), int(size * 0.61)], fill=(205, 96, 78, 58))
    sdraw.ellipse([int(size * 0.56), int(size * 0.49), int(size * 0.70), int(size * 0.61)], fill=(205, 96, 78, 58))
    # Nose tip/bridge warmth
    sdraw.ellipse([int(size * 0.46), int(size * 0.44), int(size * 0.54), int(size * 0.55)], fill=(202, 95, 76, 55))
    # Subtle forehead shadow
    sdraw.ellipse([int(size * 0.34), int(size * 0.22), int(size * 0.66), int(size * 0.34)], fill=(175, 115, 84, 35))
    shade = shade.filter(ImageFilter.GaussianBlur(radius=size * 0.028))
    img = Image.alpha_composite(img, shade)

    d = ImageDraw.Draw(img)
    white = (252, 250, 245, 255)

    def sticker_star(cx, cy, r, fill, rot_deg=0):
        pts_o, pts_i = [], []
        for i in range(10):
            ang = math.radians(i * 36 + rot_deg - 90)
            rad = r if i % 2 == 0 else r * 0.48
            pts_o.append((cx + math.cos(ang) * (rad + r * 0.25), cy + math.sin(ang) * (rad + r * 0.25)))
            pts_i.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
        d.polygon(pts_o, fill=white)
        d.polygon(pts_i, fill=fill)

    def sticker_cloud(cx, cy, s):
        pad = s * 0.18
        blobs = [(-0.34, 0.05, 0.32), (0.0, -0.14, 0.38), (0.34, 0.05, 0.30)]
        for dx, dy, r in blobs:
            d.ellipse([cx + dx * s - r * s - pad, cy + dy * s - r * s - pad,
                       cx + dx * s + r * s + pad, cy + dy * s + r * s + pad], fill=white)
        d.rectangle([cx - 0.36 * s - pad, cy, cx + 0.36 * s + pad, cy + 0.37 * s + pad], fill=white)
        for dx, dy, r in blobs:
            d.ellipse([cx + dx * s - r * s, cy + dy * s - r * s,
                       cx + dx * s + r * s, cy + dy * s + r * s], fill=(120, 198, 244, 255))
        d.rectangle([cx - 0.36 * s, cy, cx + 0.36 * s, cy + 0.37 * s], fill=(120, 198, 244, 255))
        d.ellipse([cx - 0.14 * s, cy - 0.03 * s, cx - 0.06 * s, cy + 0.06 * s], fill=(24, 28, 36, 255))
        d.ellipse([cx + 0.06 * s, cy - 0.03 * s, cx + 0.14 * s, cy + 0.06 * s], fill=(24, 28, 36, 255))

    def sticker_pill(cx, cy, w, h, bg, accent):
        pad = 5
        d.rounded_rectangle([cx - w / 2 - pad, cy - h / 2 - pad, cx + w / 2 + pad, cy + h / 2 + pad],
                            radius=h / 2 + pad, fill=white)
        d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2],
                            radius=h / 2, fill=bg)
        for i, dx in enumerate((-0.27, 0.0, 0.27)):
            r = h * 0.23
            col = accent if i == 1 else white
            d.ellipse([cx + dx * w - r, cy - r, cx + dx * w + r, cy + r], fill=col)

    def sticker_heart(cx, cy, s, fill=(235, 68, 76, 255)):
        pad = s * 0.20
        for sign in (-1, 1):
            d.ellipse([cx + sign * 0.25 * s - 0.32 * s - pad, cy - 0.32 * s - pad,
                       cx + sign * 0.25 * s + 0.32 * s + pad, cy + 0.32 * s + pad], fill=white)
        d.polygon([(cx - 0.56 * s - pad, cy + 0.04 * s), (cx + 0.56 * s + pad, cy + 0.04 * s),
                   (cx, cy + 0.64 * s + pad)], fill=white)
        for sign in (-1, 1):
            d.ellipse([cx + sign * 0.25 * s - 0.32 * s, cy - 0.32 * s,
                       cx + sign * 0.25 * s + 0.32 * s, cy + 0.32 * s], fill=fill)
        d.polygon([(cx - 0.54 * s, cy + 0.06 * s), (cx + 0.54 * s, cy + 0.06 * s),
                   (cx, cy + 0.61 * s)], fill=fill)

    def sticker_bolt(cx, cy, s, fill=(255, 206, 52, 255)):
        pts = [
            (cx + 0.10 * s, cy - 0.58 * s),
            (cx - 0.34 * s, cy + 0.05 * s),
            (cx + 0.02 * s, cy + 0.05 * s),
            (cx - 0.12 * s, cy + 0.58 * s),
            (cx + 0.36 * s, cy - 0.08 * s),
            (cx + 0.02 * s, cy - 0.08 * s),
        ]
        for dx in (-4, 0, 4):
            for dy in (-4, 0, 4):
                d.polygon([(x + dx, y + dy) for x, y in pts], fill=white)
        d.polygon(pts, fill=fill)

    def sticker_globe(cx, cy, r, bg=(40, 48, 62, 255)):
        pad = 5
        d.ellipse([cx - r - pad, cy - r - pad, cx + r + pad, cy + r + pad], fill=white)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg)
        d.ellipse([cx - r * 0.52, cy - r * 0.88, cx + r * 0.52, cy + r * 0.88], outline=white, width=2)
        d.line([cx - r * 0.88, cy, cx + r * 0.88, cy], fill=white, width=2)

    def sticker_code(cx, cy, s, bg=(124, 96, 224, 255)):
        pad = 5
        d.rounded_rectangle([cx - s - pad, cy - s * 0.68 - pad, cx + s + pad, cy + s * 0.68 + pad],
                            radius=8, fill=white)
        d.rounded_rectangle([cx - s, cy - s * 0.68, cx + s, cy + s * 0.68], radius=6, fill=bg)
        # < > brackets
        d.line([(cx - s * 0.25, cy - s * 0.3), (cx - s * 0.55, cy), (cx - s * 0.25, cy + s * 0.3)], fill=white, width=3)
        d.line([(cx + s * 0.25, cy - s * 0.3), (cx + s * 0.55, cy), (cx + s * 0.25, cy + s * 0.3)], fill=white, width=3)

    def sticker_hex_smile(cx, cy, r, bg=(108, 208, 160, 255)):
        pts_o = [(cx + math.cos(math.radians(60 * i)) * (r + 5), cy + math.sin(math.radians(60 * i)) * (r + 5)) for i in range(6)]
        pts_i = [(cx + math.cos(math.radians(60 * i)) * r, cy + math.sin(math.radians(60 * i)) * r) for i in range(6)]
        d.polygon(pts_o, fill=white)
        d.polygon(pts_i, fill=bg)
        d.ellipse([cx - r * 0.35, cy - r * 0.25, cx - r * 0.15, cy - r * 0.05], fill=(24, 28, 36, 255))
        d.ellipse([cx + r * 0.15, cy - r * 0.25, cx + r * 0.35, cy - r * 0.05], fill=(24, 28, 36, 255))
        d.arc([cx - r * 0.35, cy - r * 0.1, cx + r * 0.35, cy + r * 0.35], 15, 165, fill=(24, 28, 36, 255), width=2)

    # 9 playful die-cut stickers placed across forehead, nose bridge, cheeks & temples
    sticker_star(int(size * 0.44), int(size * 0.29), size * 0.020, (255, 208, 64, 255), rot_deg=12)
    sticker_hex_smile(int(size * 0.56), int(size * 0.30), size * 0.017)
    sticker_pill(int(size * 0.50), int(size * 0.445), size * 0.068, size * 0.024, (158, 212, 68, 255), (255, 112, 68, 255))
    sticker_cloud(int(size * 0.39), int(size * 0.50), size * 0.036)
    sticker_bolt(int(size * 0.40), int(size * 0.575), size * 0.026)
    sticker_heart(int(size * 0.595), int(size * 0.51), size * 0.026)
    sticker_code(int(size * 0.565), int(size * 0.575), size * 0.022)
    sticker_globe(int(size * 0.635), int(size * 0.415), size * 0.020)
    sticker_star(int(size * 0.365), int(size * 0.42), size * 0.014, (245, 128, 178, 255), rot_deg=-18)

    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def make_eye_texture(size=512) -> bytes:
    """Crisp pale sclera + dark brown iris + pupil + specular catchlight."""
    img = Image.new("RGB", (size, size), (246, 244, 239))
    d = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2
    d.ellipse([cx - int(size * 0.21), cy - int(size * 0.21), cx + int(size * 0.21), cy + int(size * 0.21)], fill=(38, 24, 16))
    d.ellipse([cx - int(size * 0.18), cy - int(size * 0.18), cx + int(size * 0.18), cy + int(size * 0.18)], fill=(68, 44, 28))
    d.ellipse([cx - int(size * 0.095), cy - int(size * 0.095), cx + int(size * 0.095), cy + int(size * 0.095)], fill=(12, 12, 16))
    d.ellipse([cx + int(size * 0.035), cy - int(size * 0.085), cx + int(size * 0.105), cy - int(size * 0.015)], fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def make_teeth_texture(size=256) -> bytes:
    """Curved dental row texture with subtle vertical tooth separations."""
    img = Image.new("RGB", (size, size), (246, 244, 240))
    d = ImageDraw.Draw(img)
    for i in range(1, 8):
        x = int(size * i / 8)
        d.line([(x, 0), (x, size)], fill=(214, 206, 198), width=3)
    d.line([(0, size // 2), (size, size // 2)], fill=(185, 175, 168), width=4)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def make_uv_sphere(radius=1.0, segs_u=32, segs_v=24, scale=(1.0, 1.0, 1.0), planar_front_uv=False):
    verts, norms, uvs, indices = [], [], [], []
    for iv in range(segs_v + 1):
        v = iv / segs_v
        phi = v * math.pi
        for iu in range(segs_u + 1):
            u = iu / segs_u
            theta = u * 2.0 * math.pi - math.pi
            nx = math.sin(phi) * math.sin(theta)
            ny = math.cos(phi)
            nz = math.sin(phi) * math.cos(theta)
            vx, vy, vz = nx * radius * scale[0], ny * radius * scale[1], nz * radius * scale[2]
            sn = np.array([nx / scale[0], ny / scale[1], nz / scale[2]], dtype=np.float32)
            sn /= np.linalg.norm(sn) + 1e-8
            verts.append((vx, vy, vz))
            norms.append((float(sn[0]), float(sn[1]), float(sn[2])))
            if planar_front_uv:
                uvs.append((0.5 + nx * 0.45, 0.5 - ny * 0.45))
            else:
                uvs.append((0.5 + theta / (2.0 * math.pi), v))
    stride = segs_u + 1
    for iv in range(segs_v):
        for iu in range(segs_u):
            a = iv * stride + iu
            b, c, d = a + 1, a + stride, a + stride + 1
            if iv != 0:
                indices.extend([a, c, b])
            if iv != segs_v - 1:
                indices.extend([b, c, d])
    return (
        np.array(verts, dtype=np.float32),
        np.array(norms, dtype=np.float32),
        np.array(uvs, dtype=np.float32),
        np.array(indices, dtype=np.uint16),
    )


def make_head_mesh():
    """Elongated stylized head with cheeks, narrow chin, brow ridge, and eye sockets."""
    v, n, uv, idx = make_uv_sphere(radius=0.40, segs_u=56, segs_v=42, scale=(0.86, 1.18, 0.94))
    for i in range(len(v)):
        x, y, z = v[i]
        # Taper lower jaw & elongate chin
        if y < -0.02:
            t = min(1.0, (-0.02 - y) / 0.45)
            x *= 1.0 - 0.30 * t
            z *= 1.0 - 0.16 * t
            y -= 0.04 * (t ** 1.4)
        # Cheekbone fullness
        if -0.15 < y < 0.06 and z > 0.08:
            cheek = math.exp(-((abs(x) - 0.19) ** 2) / 0.014) * math.exp(-((y + 0.04) ** 2) / 0.01)
            z += 0.024 * cheek
            x += math.copysign(0.015 * cheek, x)
        # Eye socket recess
        if 0.02 < y < 0.17 and z > 0.18:
            socket = math.exp(-((abs(x) - 0.125) ** 2) / 0.0042) * math.exp(-((y - 0.09) ** 2) / 0.0038)
            z -= 0.036 * socket
        # Slight brow ridge
        if 0.16 < y < 0.24 and z > 0.2:
            brow = math.exp(-((y - 0.19) ** 2) / 0.0018) * math.exp(-(x ** 2) / 0.04)
            z += 0.015 * brow
        v[i] = (x, y, z)

    n_acc = np.zeros_like(v)
    tris = idx.reshape(-1, 3)
    fn = np.cross(v[tris[:, 1]] - v[tris[:, 0]], v[tris[:, 2]] - v[tris[:, 0]])
    for k in range(3):
        np.add.at(n_acc, tris[:, k], fn)
    n = (n_acc / (np.linalg.norm(n_acc, axis=1, keepdims=True) + 1e-8)).astype(np.float32)
    return v, n, uv, idx


def make_cylinder(r_top=0.13, r_bot=0.15, height=0.5, segs=28):
    verts, norms, uvs, indices = [], [], [], []
    for iy in range(2):
        y = (0.5 - iy) * height
        r = r_top if iy == 0 else r_bot
        for iu in range(segs + 1):
            u = iu / segs
            ang = u * 2.0 * math.pi
            nx, nz = math.sin(ang), math.cos(ang)
            verts.append((nx * r, y, nz * r))
            norms.append((nx, 0.0, nz))
            uvs.append((u, float(iy)))
    stride = segs + 1
    for iu in range(segs):
        a, b, c, d = iu, iu + 1, iu + stride, iu + stride + 1
        indices.extend([a, c, b, b, c, d])
    return (
        np.array(verts, dtype=np.float32),
        np.array(norms, dtype=np.float32),
        np.array(uvs, dtype=np.float32),
        np.array(indices, dtype=np.uint16),
    )


def make_curved_tube(points, radii, segs=12):
    pts = np.array(points, dtype=np.float32)
    n_pts = len(pts)
    verts, norms, uvs, indices = [], [], [], []
    up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    for i in range(n_pts):
        tangent = pts[1] - pts[0] if i == 0 else (pts[-1] - pts[-2] if i == n_pts - 1 else pts[i + 1] - pts[i - 1])
        tangent = tangent / (np.linalg.norm(tangent) + 1e-8)
        ref = up if abs(np.dot(tangent, up)) < 0.92 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
        side = np.cross(tangent, ref)
        side /= np.linalg.norm(side) + 1e-8
        binorm = np.cross(side, tangent)
        r = radii[i]
        for j in range(segs + 1):
            ang = (j / segs) * 2.0 * math.pi
            dir_v = math.cos(ang) * side + math.sin(ang) * binorm
            pos = pts[i] + r * dir_v
            verts.append((float(pos[0]), float(pos[1]), float(pos[2])))
            norms.append((float(dir_v[0]), float(dir_v[1]), float(dir_v[2])))
            uvs.append((j / segs, i / max(1, n_pts - 1)))
    stride = segs + 1
    for i in range(n_pts - 1):
        for j in range(segs):
            a, b, c, d = i * stride + j, i * stride + j + 1, (i + 1) * stride + j, (i + 1) * stride + j + 1
            indices.extend([a, c, b, b, c, d])
    return (
        np.array(verts, dtype=np.float32),
        np.array(norms, dtype=np.float32),
        np.array(uvs, dtype=np.float32),
        np.array(indices, dtype=np.uint16),
    )


def look_at_quat(eye, target):
    """Return glTF quaternion [x, y, z, w] looking from eye -> target."""
    z = np.array(eye, dtype=np.float64) - np.array(target, dtype=np.float64)
    z /= np.linalg.norm(z) + 1e-12
    up = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    x = np.cross(up, z)
    x /= np.linalg.norm(x) + 1e-12
    y = np.cross(z, x)
    m = np.column_stack((x, y, z))
    tr = m[0, 0] + m[1, 1] + m[2, 2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2.0
        w = 0.25 * s
        qx = (m[2, 1] - m[1, 2]) / s
        qy = (m[0, 2] - m[2, 0]) / s
        qz = (m[1, 0] - m[0, 1]) / s
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2.0
        w = (m[2, 1] - m[1, 2]) / s
        qx = 0.25 * s
        qy = (m[0, 1] + m[1, 0]) / s
        qz = (m[0, 2] + m[2, 0]) / s
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2.0
        w = (m[0, 2] - m[2, 0]) / s
        qx = (m[0, 1] + m[1, 0]) / s
        qy = 0.25 * s
        qz = (m[1, 2] + m[2, 1]) / s
    else:
        s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2.0
        w = (m[1, 0] - m[0, 1]) / s
        qx = (m[0, 2] + m[2, 0]) / s
        qy = (m[1, 2] + m[2, 1]) / s
        qz = 0.25 * s
    return [float(qx), float(qy), float(qz), float(w)]


def build_glb():
    bin_chunks = bytearray()
    buffer_views, accessors, images, textures, materials, meshes, nodes = [], [], [], [], [], [], []

    def append_bytes(data: bytes):
        off = len(bin_chunks)
        bin_chunks.extend(data)
        while len(bin_chunks) % 4 != 0:
            bin_chunks.append(0)
        return off, len(data)

    def add_image_material(png_bytes: bytes, roughness=0.58, metalness=0.02):
        off, length = append_bytes(png_bytes)
        bv = len(buffer_views); buffer_views.append({"buffer": 0, "byteOffset": off, "byteLength": length})
        im = len(images); images.append({"bufferView": bv, "mimeType": "image/png"})
        tx = len(textures); textures.append({"source": im})
        mt = len(materials)
        materials.append({"pbrMetallicRoughness": {"baseColorTexture": {"index": tx}, "roughnessFactor": roughness, "metallicFactor": metalness}})
        return mt

    def add_pbr_material(rgba, roughness=0.6, metalness=0.0):
        mt = len(materials)
        materials.append({"pbrMetallicRoughness": {"baseColorFactor": list(rgba), "roughnessFactor": roughness, "metallicFactor": metalness}})
        return mt

    def add_mesh(name, v, n, uv, idx, mat_idx):
        vo, vl = append_bytes(v.tobytes())
        no, nl = append_bytes(n.tobytes())
        uo, ul = append_bytes(uv.tobytes())
        io_, il = append_bytes(idx.tobytes())
        bv_v = len(buffer_views); buffer_views.append({"buffer": 0, "byteOffset": vo, "byteLength": vl, "target": 34962})
        bv_n = len(buffer_views); buffer_views.append({"buffer": 0, "byteOffset": no, "byteLength": nl, "target": 34962})
        bv_u = len(buffer_views); buffer_views.append({"buffer": 0, "byteOffset": uo, "byteLength": ul, "target": 34962})
        bv_i = len(buffer_views); buffer_views.append({"buffer": 0, "byteOffset": io_, "byteLength": il, "target": 34963})
        av = len(accessors); accessors.append({"bufferView": bv_v, "componentType": 5126, "count": len(v), "type": "VEC3", "min": v.min(axis=0).tolist(), "max": v.max(axis=0).tolist()})
        an = len(accessors); accessors.append({"bufferView": bv_n, "componentType": 5126, "count": len(n), "type": "VEC3"})
        au = len(accessors); accessors.append({"bufferView": bv_u, "componentType": 5126, "count": len(uv), "type": "VEC2"})
        ai = len(accessors); accessors.append({"bufferView": bv_i, "componentType": 5123, "count": len(idx), "type": "SCALAR"})
        mi = len(meshes)
        meshes.append({"name": name, "primitives": [{"attributes": {"POSITION": av, "NORMAL": an, "TEXCOORD_0": au}, "indices": ai, "material": mat_idx}]})
        return mi

    # Exact linear RGB matching sRGB (212, 148, 112) so neck/ears/eyelids match head texture seamlessly!
    def srgb_to_lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    skin_lin = (srgb_to_lin(212), srgb_to_lin(148), srgb_to_lin(112), 1.0)
    mat_face = add_image_material(make_face_texture(1024), roughness=0.58, metalness=0.02)
    mat_eye = add_image_material(make_eye_texture(512), roughness=0.14, metalness=0.04)
    mat_teeth = add_image_material(make_teeth_texture(256), roughness=0.22, metalness=0.04)
    mat_skin = add_pbr_material(skin_lin, roughness=0.58, metalness=0.02)
    mat_hair = add_pbr_material((0.022, 0.022, 0.026, 1.0), roughness=0.76, metalness=0.03)
    mat_shirt = add_pbr_material((0.028, 0.030, 0.036, 1.0), roughness=0.86, metalness=0.02)
    mat_lip = add_pbr_material((0.36, 0.13, 0.10, 1.0), roughness=0.52, metalness=0.02)
    mat_cavity = add_pbr_material((0.05, 0.02, 0.02, 1.0), roughness=0.9, metalness=0.0)

    # Meshes
    m_head = add_mesh("head", *make_head_mesh(), mat_face)
    m_neck = add_mesh("neck", *make_cylinder(0.115, 0.14, 0.50, 28), mat_skin)
    m_torso = add_mesh("torso", *make_uv_sphere(0.56, 32, 24, (1.16, 0.86, 0.70)), mat_shirt)
    m_collar = add_mesh("collar", *make_cylinder(0.155, 0.19, 0.09, 28), mat_shirt)
    m_ear = add_mesh("ear", *make_uv_sphere(0.095, 18, 14, (0.42, 0.96, 0.62)), mat_skin)
    m_nose = add_mesh("nose", *make_uv_sphere(0.062, 18, 14, (0.78, 1.25, 0.92)), mat_skin)
    m_eye = add_mesh("eye", *make_uv_sphere(0.086, 28, 22, (1.0, 1.0, 1.0), planar_front_uv=True), mat_eye)
    m_eyelid = add_mesh("eyelid", *make_uv_sphere(0.090, 20, 14, (1.03, 0.55, 1.03)), mat_skin)

    # Curved thick eyebrows
    brow_pts = [(-0.075, -0.015, -0.01), (0.0, 0.015, 0.01), (0.075, 0.005, 0.0)]
    m_brow = add_mesh("eyebrow", *make_curved_tube(brow_pts, [0.018, 0.024, 0.016], 10), mat_hair)

    # Curved teeth arch + asymmetrical worried grimace lips
    teeth_pts = [(-0.085, -0.015, -0.015), (-0.04, 0.006, 0.01), (0.0, 0.01, 0.016), (0.045, 0.004, 0.01), (0.09, -0.02, -0.015)]
    m_teeth = add_mesh("teeth_arch", *make_curved_tube(teeth_pts, [0.018, 0.026, 0.028, 0.026, 0.018], 10), mat_teeth)
    m_cavity = add_mesh("mouth_cavity", *make_curved_tube(teeth_pts, [0.022, 0.032, 0.034, 0.032, 0.022], 10), mat_cavity)

    lip_top_pts = [(-0.125, -0.048, -0.015), (-0.06, 0.022, 0.022), (0.0, 0.030, 0.028), (0.065, 0.026, 0.024), (0.135, -0.038, -0.015)]
    m_lip_t = add_mesh("lip_top", *make_curved_tube(lip_top_pts, [0.012, 0.016, 0.017, 0.016, 0.012], 10), mat_lip)

    lip_bot_pts = [(-0.125, -0.048, -0.015), (-0.06, -0.040, 0.020), (0.0, -0.038, 0.024), (0.065, -0.034, 0.022), (0.135, -0.038, -0.015)]
    m_lip_b = add_mesh("lip_bot", *make_curved_tube(lip_bot_pts, [0.012, 0.017, 0.018, 0.017, 0.012], 10), mat_lip)

    # Layered sculpted hair cap + 14 tousled locks
    m_hair_cap = add_mesh("hair_cap", *make_uv_sphere(0.39, 32, 24, (0.94, 1.04, 1.02)), mat_hair)
    lock_specs = [
        ("hair_lock_1", [(0.0, 0.45, 0.04), (-0.03, 0.36, 0.25), (-0.07, 0.23, 0.36)], [0.085, 0.070, 0.022]),
        ("hair_lock_2", [(0.07, 0.46, 0.05), (0.10, 0.36, 0.26), (0.08, 0.21, 0.37)], [0.090, 0.075, 0.022]),
        ("hair_lock_3", [(-0.12, 0.42, 0.06), (-0.19, 0.32, 0.23), (-0.18, 0.19, 0.32)], [0.080, 0.068, 0.022]),
        ("hair_lock_4", [(0.16, 0.42, 0.05), (0.22, 0.31, 0.22), (0.20, 0.18, 0.31)], [0.080, 0.068, 0.022]),
        ("hair_lock_5", [(-0.26, 0.33, 0.02), (-0.32, 0.21, 0.12), (-0.31, 0.10, 0.18)], [0.075, 0.060, 0.024]),
        ("hair_lock_6", [(0.26, 0.33, 0.02), (0.32, 0.21, 0.12), (0.31, 0.10, 0.18)], [0.075, 0.060, 0.024]),
        ("hair_lock_7", [(0.0, 0.49, -0.05), (0.03, 0.44, 0.14), (0.01, 0.35, 0.29)], [0.095, 0.080, 0.028]),
        ("hair_lock_8", [(-0.08, 0.48, -0.04), (-0.14, 0.43, 0.12), (-0.16, 0.34, 0.26)], [0.085, 0.072, 0.025]),
        ("hair_lock_9", [(0.10, 0.48, -0.04), (0.16, 0.43, 0.12), (0.18, 0.34, 0.26)], [0.085, 0.072, 0.025]),
        ("hair_lock_10", [(-0.22, 0.38, -0.06), (-0.30, 0.30, 0.02), (-0.34, 0.20, 0.08)], [0.080, 0.065, 0.024]),
        ("hair_lock_11", [(0.22, 0.38, -0.06), (0.30, 0.30, 0.02), (0.34, 0.20, 0.08)], [0.080, 0.065, 0.024]),
        ("hair_lock_12", [(0.0, 0.44, -0.20), (-0.06, 0.34, -0.32), (-0.08, 0.20, -0.35)], [0.095, 0.080, 0.030]),
    ]
    lock_meshes = [(nm, add_mesh(nm, *make_curved_tube(pts, rads, 10), mat_hair)) for nm, pts, rads in lock_specs]

    def add_node(name, mesh=None, translation=None, rotation=None, scale=None, children=None, camera=None):
        idx_n = len(nodes)
        nd = {"name": name}
        if mesh is not None:
            nd["mesh"] = mesh
        if camera is not None:
            nd["camera"] = camera
        if translation is not None:
            nd["translation"] = [float(x) for x in translation]
        if rotation is not None:
            nd["rotation"] = [float(x) for x in rotation]
        if scale is not None:
            nd["scale"] = [float(x) for x in scale]
        if children is not None:
            nd["children"] = children
        nodes.append(nd)
        return idx_n

    # Head children
    n_head_mesh = add_node("head_mesh", mesh=m_head)
    n_ear_l = add_node("ear_L", mesh=m_ear, translation=(-0.355, -0.01, -0.02), rotation=(0, 0, 0.14, 0.990))
    n_ear_r = add_node("ear_R", mesh=m_ear, translation=(0.355, -0.01, -0.02), rotation=(0, 0, -0.14, 0.990))
    n_nose = add_node("nose", mesh=m_nose, translation=(0.0, -0.025, 0.365))

    # Lowercase `eye` mesh names preserved for contract
    n_eye_l = add_node("eye_l", mesh=m_eye, translation=(-0.118, 0.082, 0.305))
    n_eye_r = add_node("eye_r", mesh=m_eye, translation=(0.118, 0.082, 0.305))
    n_lid_l = add_node("eyelid_L", mesh=m_eyelid, translation=(-0.118, 0.125, 0.305), scale=(1.0, 0.22, 1.0))
    n_lid_r = add_node("eyelid_R", mesh=m_eyelid, translation=(0.118, 0.125, 0.305), scale=(1.0, 0.22, 1.0))

    n_brow_l = add_node("eyebrow_L", mesh=m_brow, translation=(-0.125, 0.195, 0.33), rotation=(0, 0, 0.16, 0.987))
    n_brow_r = add_node("eyebrow_R", mesh=m_brow, translation=(0.125, 0.195, 0.33), rotation=(0, 0, -0.16, 0.987))

    n_cavity = add_node("mouth_cavity", mesh=m_cavity, translation=(0.0, -0.182, 0.315))
    n_teeth = add_node("teeth_arch", mesh=m_teeth, translation=(0.0, -0.182, 0.328))
    n_lip_t = add_node("lip_top", mesh=m_lip_t, translation=(0.0, -0.168, 0.328))
    n_lip_b = add_node("lip_bot", mesh=m_lip_b, translation=(0.0, -0.172, 0.328))

    n_hair_cap = add_node("hair_cap", mesh=m_hair_cap, translation=(0.0, 0.12, -0.05))
    n_locks = [add_node(nm, mesh=mi) for nm, mi in lock_meshes]

    n_head_group = add_node(
        "head_group",
        translation=(0.0, 0.88, 0.0),
        children=[
            n_head_mesh, n_ear_l, n_ear_r, n_nose,
            n_eye_l, n_eye_r, n_lid_l, n_lid_r,
            n_brow_l, n_brow_r,
            n_cavity, n_teeth, n_lip_t, n_lip_b,
            n_hair_cap, *n_locks,
        ],
    )
    n_neck = add_node("neck", mesh=m_neck, translation=(0.0, 0.25, -0.02))
    n_collar = add_node("collar", mesh=m_collar, translation=(0.0, 0.03, -0.01))
    n_torso = add_node("torso", mesh=m_torso, translation=(0.0, -0.42, -0.02))
    n_bust = add_node("swapnil_bust", children=[n_torso, n_collar, n_neck, n_head_group])

    # Focus anchor empties (`focus-0`, `focus-1`..`focus-5`, `focus-works`)
    focus_positions = {
        "focus-0": [0.0, 0.72, 0.0],
        "focus-1": [0.18, 0.82, 0.0],
        "focus-2": [0.22, 0.72, 0.0],
        "focus-3": [0.18, 0.62, 0.0],
        "focus-4": [0.20, 0.78, 0.0],
        "focus-5": [0.14, 0.70, 0.0],
        "focus-works": [0.0, 0.62, 0.0],
    }
    focus_nodes = [add_node(nm, translation=pos) for nm, pos in focus_positions.items()]

    # Camera + CameraAction clip (24fps)
    cam_keyframes = [
        (0, [0.0, 0.74, 3.25], [0.0, 0.72, 0.0]),
        (50, [-1.25, 0.92, 2.85], [0.18, 0.82, 0.0]),
        (100, [-1.45, 0.70, 2.65], [0.22, 0.72, 0.0]),
        (150, [-1.20, 0.56, 2.85], [0.18, 0.62, 0.0]),
        (200, [-1.38, 0.86, 2.70], [0.20, 0.78, 0.0]),
        (250, [-1.05, 0.76, 2.90], [0.14, 0.70, 0.0]),
        (TOTAL_FRAMES, [0.32, 0.88, 3.70], [0.0, 0.62, 0.0]),
    ]

    n_cam = add_node("Camera", camera=0, translation=cam_keyframes[0][1], rotation=look_at_quat(cam_keyframes[0][1], cam_keyframes[0][2]))

    times = np.array([kf[0] / FPS for kf in cam_keyframes], dtype=np.float32)
    cam_pos_arr = np.array([kf[1] for kf in cam_keyframes], dtype=np.float32)
    cam_rot_arr = np.array([look_at_quat(kf[1], kf[2]) for kf in cam_keyframes], dtype=np.float32)

    to, tl = append_bytes(times.tobytes())
    po, pl = append_bytes(cam_pos_arr.tobytes())
    ro, rl = append_bytes(cam_rot_arr.tobytes())

    bv_t = len(buffer_views); buffer_views.append({"buffer": 0, "byteOffset": to, "byteLength": tl})
    bv_p = len(buffer_views); buffer_views.append({"buffer": 0, "byteOffset": po, "byteLength": pl})
    bv_r = len(buffer_views); buffer_views.append({"buffer": 0, "byteOffset": ro, "byteLength": rl})

    acc_t = len(accessors); accessors.append({"bufferView": bv_t, "componentType": 5126, "count": len(times), "type": "SCALAR", "min": [float(times.min())], "max": [float(times.max())]})
    acc_p = len(accessors); accessors.append({"bufferView": bv_p, "componentType": 5126, "count": len(cam_pos_arr), "type": "VEC3"})
    acc_r = len(accessors); accessors.append({"bufferView": bv_r, "componentType": 5126, "count": len(cam_rot_arr), "type": "VEC4"})

    gltf = {
        "asset": {"version": "2.0", "generator": "swapnil-portfolio-me-glb"},
        "scene": 0,
        "scenes": [{"nodes": [n_bust, n_cam, *focus_nodes]}],
        "cameras": [{"type": "perspective", "perspective": {"yfov": math.radians(36.0), "znear": 0.1, "zfar": 500.0}}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "textures": textures,
        "images": images,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_chunks)}],
        "animations": [{
            "name": "CameraAction",
            "samplers": [
                {"input": acc_t, "interpolation": "LINEAR", "output": acc_p},
                {"input": acc_t, "interpolation": "LINEAR", "output": acc_r},
            ],
            "channels": [
                {"sampler": 0, "target": {"node": n_cam, "path": "translation"}},
                {"sampler": 1, "target": {"node": n_cam, "path": "rotation"}},
            ],
        }],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "
    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_chunks)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_len))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(bin_chunks), 0x004E4942))
        f.write(bin_chunks)

    print(f"Wrote {OUT_PATH} ({os.path.getsize(OUT_PATH) / 1024:.1f} KB)")


if __name__ == "__main__":
    build_glb()
