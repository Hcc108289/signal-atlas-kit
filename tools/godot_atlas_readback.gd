extends SceneTree
# Inspect first-party generated atlas assets with Godot's native texture APIs.
# This is resource readback, not rendered screenshots or GPU qualification.
func _initialize() -> void:
    var args:=OS.get_cmdline_user_args()
    if args.size()!=2:
        printerr("usage: godot --headless --script inspect.gd -- ATLAS.svg FRAMES.json")
        quit(2)
        return
    var image:=Image.load_from_file(args[0])
    var raw:Variant=JSON.parse_string(FileAccess.get_file_as_string(args[1]))
    if image==null or image.is_empty() or not raw is Dictionary:
        quit(2)
        return
    image.convert(Image.FORMAT_RGBA8)
    if image.get_width()!=int(raw.width) or image.get_height()!=int(raw.height):
        quit(2)
        return
    var atlas:=ImageTexture.create_from_image(image)
    var out:={}
    if raw.get("schema")!="hephaestus.frames.v1" or raw.get("asset")!="atlas.svg" or not raw.get("frames") is Array or raw.frames.size()!=3:
        printerr("expected generated Hephaestus atlas and frame manifest")
        quit(2)
        return
    for entry:Dictionary in raw.frames:
        if not entry.get("pivot") is Array or entry.pivot.size()!=2:
            printerr("expected a two-coordinate frame pivot")
            quit(2)
            return
        var box:=Rect2i(int(entry.x),int(entry.y),int(entry.w),int(entry.h))
        if not Rect2i(0,0,image.get_width(),image.get_height()).encloses(box) or box.size.x<=0 or box.size.y<=0:
            quit(2)
            return
        var frame:=AtlasTexture.new()
        frame.atlas=atlas
        frame.region=Rect2(box)
        frame.filter_clip=true
        var crop:=frame.get_image()
        var oracle:=image.get_region(box)
        if crop==null or crop.get_data()!=oracle.get_data():
            quit(2)
            return
        var ctx:=HashingContext.new()
        ctx.start(HashingContext.HASH_SHA256)
        ctx.update(crop.get_data())
        var rgba:=ctx.finish().hex_encode()
        var opacity:=0
        for y in range(crop.get_height()):
            for x in range(crop.get_width()):
                if crop.get_pixel(x,y).a>0.0:
                    opacity+=1
        out[entry.id]={"x":box.position.x,"y":box.position.y,"w":crop.get_width(),"h":crop.get_height(),
            "pivot":entry.pivot,"rgba_sha256":rgba,"nontransparent":opacity}
    var layout:="OTHER_LAYOUT"
    if out.has("scope") and out.has("samples") and out.has("marker"):
        var common:=true
        for id in ["scope","samples","marker"]:
            var f:Dictionary=out[id]
            common=common and f.y==4 and f.w==24 and f.h==24 and f.pivot[0]==12 and f.pivot[1]==12
        if common and out.scope.x==4 and out.marker.x==60:
            if out.samples.x==32:
                layout="CORRECTED_LAYOUT"
            elif out.samples.x==39:
                layout="LEGACY_OFFSET"
    print(JSON.stringify({"layout":layout,"engine":Engine.get_version_info().string,
        "method":"AtlasTexture.get_image","frames":out,"draw_frame_tested":false}))
    quit(0)
