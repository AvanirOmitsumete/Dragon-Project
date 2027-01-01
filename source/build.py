import bpy, sys, bmesh, json, numpy as np; S = sys.argv[-1]; D = S + "/"; sys.path.insert(0, D); import geo, hairgeo
from pearl import film
bpy.ops.wm.read_factory_settings(use_empty=True); M = geo.make(); o, uv, pg, ce, nm = geo.to_blender(M); me = o.data; R = {**json.load(open(D + "rect.json")), "hair": (0, 0, 1, 1)}; r = np.array([R[k] for k in pg]); U = np.c_[r[:, 0] + uv[:, 0] * r[:, 2], 1 - (r[:, 1] + uv[:, 1] * r[:, 3])]
assert len(me.vertices) == len(U); L = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", L); me.uv_layers.new(name="UVMap").data.foreach_set("uv", U[L].astype("f").ravel())
for n, v, t in (("center", ce, "FLOAT_VECTOR"),): me.attributes.new(n, t, "POINT").data.foreach_set("vector", v.astype("f").ravel())
me.attributes.new("jaw", "FLOAT", "POINT").data.foreach_set("value", np.concatenate([np.full(len(p["co"]), -1.) if p["jw"] is None else p["jw"] for p in M.parts]).astype("f"))
HT = np.concatenate([p.get("ht", np.full(len(p["co"]), -1.)) for p in M.parts]).astype("f"); HN = np.concatenate([p["nrm"] * (1, -1, 1) if "nrm" in p else np.zeros((len(p["co"]), 3)) for p in M.parts]).tolist(); me.attributes.new("ht", "FLOAT", "POINT").data.foreach_set("value", HT); me.attributes.new("old", "INT", "POINT").data.foreach_set("value", np.arange(len(U), dtype="i"))      # ht = place along a strand, 0 root .. 1 tip, -1 not hair
o["chains"] = json.dumps({k: (v * (1, -1, 1)).round(4).tolist() for k, v in hairgeo.chains(M).items()}); o["locks"] = json.dumps({p["name"]: (p["chain"], p["hjaw"], (p["root"] * (1, -1, 1)).round(4).tolist()) for p in M.parts if "ht" in p})
me.update()
def flow(me):
    """limbs grow out of the body like muscle: near the place where two shapes meet, both swell toward each other (a smooth union without new faces)"""
    from mathutils.bvhtree import BVHTree; pt = np.empty(len(me.vertices), "i"); me.attributes["part"].data.foreach_get("value", pt); nn = np.array([p["name"].split(".")[0] for p in M.parts])[pt]; sd = np.array([v.co.x for v in me.vertices]) > 0; co = [v.co.copy() for v in me.vertices]; no = [v.normal.copy() for v in me.vertices]; mv = [v * 0 for v in co]
    tree = lambda on: BVHTree.FromPolygons(co, [p.vertices[:] for p in me.polygons if on[p.vertices[0]]]); body = nn == "body"; TB = tree(body)
    for n, k in (("fleg", .15), ("hleg", .16), ("arm", .09)):
        if n not in nn: continue
        for s in (True, False):
            limb = (nn == n) & (sd == s)
            for who, T in ((limb, TB), (body, tree(limb))):
                for i in np.flatnonzero(who):
                    c, _, _, d = T.find_nearest(co[i], k)
                    if c is not None: mv[i] += no[i] * ((k - d) ** 2 / (4 * k))
    for i in np.flatnonzero(body & (np.abs([c.x for c in co]) < 1e-5)): mv[i].x = 0
    me.vertices.foreach_set("co", np.array([a + b for a, b in zip(co, mv)], "f").ravel()); me.update(); print("GEO joins swell by up to %.3f m" % max(v.length for v in mv))
def blend_normals(me):
    """legs and wing arms take the body's shading where they leave it, so the join does not show"""
    from mathutils.bvhtree import BVHTree; pt = np.empty(len(me.vertices), "i"); me.attributes["part"].data.foreach_get("value", pt); nn = [p["name"].split(".")[0] for p in M.parts]; body = [p.vertices[:] for p in me.polygons if nn[pt[p.vertices[0]]] == "body"]; T = BVHTree.FromPolygons([v.co for v in me.vertices], body); vn = [v.normal.copy() for v in me.vertices]
    seam = {}
    for i, v in enumerate(me.vertices):
        if nn[pt[i]] in ("body", "skull", "jaw") and abs(v.co.x) < 1e-4: vn[i].x = 0; vn[i].normalize()
        if nn[pt[i]] in ("skull", "jaw"): k_ = tuple(round(x * 2e4) for x in v.co); seam.setdefault(k_, []).append(i)
        r = {"fleg": .12, "hleg": .12, "arm": .16}.get(nn[pt[i]])
        if r:
            c, n, f, d = T.find_nearest(v.co); s = (v.co - c).dot(n); s = max(s, 0) / r; w = 1 - min(s, 1); w = w * w * (3 - 2 * w)
            if w > 0: vn[i] = (vn[i] * (1 - w) + n * w).normalized()
    for q in seam.values():   # upper and lower face meet behind the mouth corner: one shading
        s = sum((vn[i] for i in q), vn[q[0]] * 0).normalized()
        for i in q: vn[i] = s
    for i in np.flatnonzero(HT >= 0): vn[i] = HN[at_[i]]
    me.normals_split_custom_set_from_vertices(vn)
me.attributes.new("part", "INT", "POINT").data.foreach_set("value", nm.astype("i")); o["parts"] = json.dumps([p["name"] for p in M.parts]); o["pages"] = json.dumps(sorted({p["page"] for p in M.parts}))
bm = bmesh.new(); bm.from_mesh(me); pl = bm.verts.layers.int["part"]; ol = bm.verts.layers.float_vector.new("out"); bm.verts.ensure_lookup_table(); shells = {i for i, p in enumerate(M.parts) if p["name"].split(".")[0].rstrip("01") in ("membrane", "elbowfin", "finback", "finridge", "ear")}
for k in shells:   # two thin layers: each one faces away from the other
    ix = np.where(nm == k)[0]; h = len(ix) // 2; assert len(ix) == 2 * h and ix[-1] - ix[0] == 2 * h - 1
    for a, b in zip(ix[:h], ix[h:]): d = bm.verts[a].co - bm.verts[b].co; bm.verts[a][ol] = d; bm.verts[b][ol] = -d
mid = {}
for v in bm.verts:   # sew the middle seam, each part to itself only
    n_ = M.parts[v[pl]]["name"].split(".")[0]
    if n_ in ("body", "skull", "jaw", "palate", "mfloor", "tongue", "throat") and abs(v.co.x) < 1e-5: mid.setdefault(n_, []).append(v)
for q in mid.values(): bmesh.ops.remove_doubles(bm, verts=q, dist=1e-5)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); fea = {i for i, p in enumerate(M.parts) if p['name'].startswith('fea')}; hair = {i for i, p in enumerate(M.parts) if p['page'] == 'hair'}; known = {i for i, p in enumerate(M.parts) if p['out'] is not None}; bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.verts[0][pl] not in fea | shells | known | hair])
bm.normal_update()
for f in bm.faces:
    if f.verts[0][pl] in shells and sum((v[ol].normalized() for v in f.verts), f.normal * 0).dot(f.normal) < 0: f.normal_flip()
by = {}
for f in bm.faces: by.setdefault(f.verts[0][pl], []).append(f)
from mathutils import Vector
for i in known:   # open sheets of the head: turned to the side each part names (x back, y down, l sideways -> Blender)
    p = M.parts[i]; o_ = p["out"].reshape(-1, 3)[:, [2, 0, 1]] * (1, 1, -1); T_ = geo.V; c_ = p["co"] * (1, -1, 1); s = 0
    from mathutils.kdtree import KDTree
    kd = KDTree(len(c_)); [kd.insert(q, k) for k, q in enumerate(c_)]; kd.balance()
    for f in by.get(i, []): s += f.normal.dot(Vector(o_[kd.find(f.verts[1].co)[1]])) * f.calc_area()
    if s < 0: [f.normal_flip() for f in by[i]]
bm.verts.layers.float_vector.remove(ol); pl = bm.verts.layers.int["part"]
bm.normal_update()

bm.verts.index_update()
first = {}
for v in bm.verts:
    if v[pl] in fea: first[v[pl]] = min(first.get(v[pl], 1 << 30), v.index)
for f in bm.faces:
    k = f.verts[0][pl]
    if k in fea and (f.normal.z > 0) != (all((v.index - first[k]) % 6 < 3 for v in f.verts)): f.normal_flip()
bm.to_mesh(me); bm.free(); me.shade_smooth(); at_ = np.empty(len(me.vertices), "i"); me.attributes["old"].data.foreach_get("value", at_); HT = HT[at_]; flow(me); blend_normals(me); me.attributes.remove(me.attributes["old"]); m = bpy.data.materials.new("PearlDragon"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Emission Strength"].default_value = 1; b.inputs["Coat Weight"].default_value = .35; b.inputs["Coat Roughness"].default_value = .14; b.inputs["IOR"].default_value = 1.48; b.inputs["Specular IOR Level"].default_value = .55
def tex(f, cs): n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.new(f, 8, 8); n.image.source = "FILE"; n.image.filepath = D + f; n.image.colorspace_settings.name = cs; return n
nt.links.new(tex("color.png", "sRGB").outputs[0], b.inputs["Base Color"]); sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tex("orm.png", "Non-Color").outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[1], b.inputs["Roughness"]); nt.links.new(sp.outputs[2], b.inputs["Metallic"]); film(nt, b, tex("film.png", "Non-Color")); nt.links.new(tex("glow.png", "sRGB").outputs[0], b.inputs["Emission Color"]); k = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tex("normal.png", "Non-Color").outputs[0], k.inputs["Color"]); nt.links.new(k.outputs[0], b.inputs["Normal"]); me.materials.append(m)
# ---- hair: its own see-through material; double sided, soft edges (glb.py swaps in a hard cut-out for the game file)
h = bpy.data.materials.new("PearlHair"); h.use_nodes = True; nt = h.node_tree; b = nt.nodes["Principled BSDF"]; c = tex("hair_color.png", "sRGB"); k = nt.nodes.new("ShaderNodeNormalMap"); k.inputs[0].default_value = .8; [nt.links.new(x, y) for x, y in ((c.outputs[0], b.inputs["Base Color"]), (c.outputs[1], b.inputs["Alpha"]), (tex("hair_normal.png", "Non-Color").outputs[0], k.inputs["Color"]), (k.outputs[0], b.inputs["Normal"]))]; b.inputs["Roughness"].default_value = .38; b.inputs["Specular IOR Level"].default_value = .55; me.materials.append(h)
pt = np.empty(len(me.vertices), "i"); me.attributes["part"].data.foreach_get("value", pt); mi = np.array([pt[p.vertices[0]] in hair for p in me.polygons], "i"); me.polygons.foreach_set("material_index", mi); fn = np.array([(p.normal @ __import__("mathutils").Vector(HN[at_[p.vertices[0]]])) > 0 for p in me.polygons if p.material_index]); assert fn.mean() > .9, "hair cards face inwards"
bpy.context.scene.cycles.transparent_max_bounces = 48; print("GEO hair cards", int(mi.sum()) // (hairgeo.K - 1), "locks", len(hair), "chains", len(json.loads(o["chains"])), "faces out %.3f" % fn.mean())
print("GEO verts", len(me.vertices), "tris", sum(len(p.vertices) - 2 for p in me.polygons)); bpy.ops.wm.save_as_mainfile(filepath=D + "tex.blend")
