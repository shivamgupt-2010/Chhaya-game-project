extends Node3D
## Async 6x6 Lazy-Loading Chunk Streaming Manager for Dharagarh V2 (1.2 x 1.2 km).
## Rings around player:
##   Ring 0 (<= 1 chunk):  LOD0 terrain + trimesh collision + full MultiMesh flora
##   Ring 1 (2 chunks):    LOD1 terrain + trees only (no grass/ferns/pebbles)
##   Ring 2 (3 chunks):    LOD2 terrain HLOD only
##   Ring 3 (> 3 chunks):  Unloaded & freed (target: locked 60 FPS on Forward+!)

const CHUNK_DIR := "res://assets/v2/chunks/"
const FLORA_DIR := "res://assets/v2/flora/"
const CHUNK_SIZE := 200.0
const HALF := 600.0
const GRID_N := 6

var terrain_mat: ShaderMaterial
var foliage_mat: ShaderMaterial
var boulder_mat: StandardMaterial3D

var _chunk_nodes: Dictionary = {}  # id -> Node3D
var _chunk_ring: Dictionary = {}  # id -> int
var _flora_meshes: Dictionary = {}  # name -> Mesh
var _last_cell := Vector2i(-99, -99)


func setup(t_mat: ShaderMaterial, f_mat: ShaderMaterial) -> void:
	terrain_mat = t_mat
	foliage_mat = f_mat
	boulder_mat = StandardMaterial3D.new()
	boulder_mat.albedo_color = Color(0.29, 0.33, 0.27)
	boulder_mat.roughness = 0.86
	for fn in ["broadleaf_tree", "conifer_pine", "temperate_fern", "mossy_boulder", "meadow_grass"]:
		var p := FLORA_DIR + fn + ".glb"
		if FileAccess.file_exists(p):
			_flora_meshes[fn] = _first_mesh(p)


func cell_for(pos: Vector3) -> Vector2i:
	var c := clampi(int(floor((pos.x + HALF) / CHUNK_SIZE)), 0, GRID_N - 1)
	var r := clampi(int(floor((pos.z + HALF) / CHUNK_SIZE)), 0, GRID_N - 1)
	return Vector2i(c, r)


func chunk_id(c: int, r: int) -> String:
	return "ABCDEF"[c] + str(r + 1)


func update_around(pos: Vector3) -> String:
	var cur := cell_for(pos)
	var cur_id := chunk_id(cur.x, cur.y)
	if cur == _last_cell:
		return cur_id
	_last_cell = cur

	for r in GRID_N:
		for c in GRID_N:
			var id := chunk_id(c, r)
			var dist := maxi(absi(c - cur.x), absi(r - cur.y))
			var want_ring := dist if dist <= 2 else 3
			if want_ring >= 3:
				if _chunk_nodes.has(id):
					(_chunk_nodes[id] as Node3D).queue_free()
					_chunk_nodes.erase(id)
					_chunk_ring.erase(id)
				continue
			if _chunk_ring.get(id, -1) == want_ring:
				continue
			_load_chunk_ring(id, want_ring)
	return cur_id


func _load_chunk_ring(id: String, ring: int) -> void:
	if _chunk_nodes.has(id):
		(_chunk_nodes[id] as Node3D).queue_free()
		_chunk_nodes.erase(id)
	var suffix := "" if ring == 0 else ("_lod1" if ring == 1 else "_lod2")
	var glb_path := CHUNK_DIR + "chunk_" + id + suffix + ".glb"
	if not FileAccess.file_exists(glb_path):
		return
	var holder := Node3D.new()
	holder.name = "Chunk_" + id + "_R" + str(ring)
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	if doc.append_from_file(glb_path, st) != OK:
		return
	var mesh_root := doc.generate_scene(st) as Node3D
	holder.add_child(mesh_root)
	for mi in mesh_root.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		m.material_override = terrain_mat
		m.cast_shadow = (
			GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			if ring == 0
			else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		)
		if ring == 0 and m.mesh != null:
			m.create_trimesh_collision()
	if ring <= 1:
		_attach_scatter(holder, id, ring)
	add_child(holder)
	_chunk_nodes[id] = holder
	_chunk_ring[id] = ring


func _attach_scatter(holder: Node3D, id: String, ring: int) -> void:
	var mp := CHUNK_DIR + "chunk_" + id + "_manifest.json"
	if not FileAccess.file_exists(mp):
		return
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(mp))
	if typeof(data) != TYPE_DICTIONARY:
		return
	var sc: Dictionary = (data as Dictionary).get("scatter", {}) as Dictionary
	var keys := (
		["broadleaf_tree", "conifer_pine", "temperate_fern", "mossy_boulder", "meadow_grass"]
		if ring == 0
		else ["broadleaf_tree", "conifer_pine"]
	)
	for k in keys:
		var list: Array = sc.get(k, []) as Array
		if list.is_empty() or not _flora_meshes.has(k):
			continue
		var mesh: Mesh = _flora_meshes[k] as Mesh
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = mesh
		mm.instance_count = list.size()
		for i in list.size():
			var it: Array = list[i] as Array
			var basis := (
				Basis(Vector3.UP, float(it[4])) * Basis.from_scale(Vector3.ONE * float(it[3]))
			)
			mm.set_instance_transform(
				i, Transform3D(basis, Vector3(float(it[0]), float(it[1]), float(it[2])))
			)
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "MM_" + k
		mmi.multimesh = mm
		if k == "mossy_boulder":
			mmi.material_override = boulder_mat
		elif k == "meadow_grass":
			mmi.material_override = foliage_mat
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mmi.visibility_range_end = 115.0
		elif k == "temperate_fern":
			# Preserve embedded RGBA alpha-cutout fern frond texture!
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mmi.visibility_range_end = 125.0
		else:
			# Preserve V4 fractal-branched bark + alpha-cutout Deodar/Oak botanical cards!
			mmi.visibility_range_end = 480.0
		holder.add_child(mmi)


func _first_mesh(path: String) -> Mesh:
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	if doc.append_from_file(path, st) != OK:
		return null
	var sc := doc.generate_scene(st) as Node3D
	var found := sc.find_children("*", "MeshInstance3D", true, false)
	var out: Mesh = (found[0] as MeshInstance3D).mesh if found.size() > 0 else null
	sc.queue_free()
	return out
