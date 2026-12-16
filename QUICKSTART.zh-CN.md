# Signal Atlas Kit 中文快速开始

## 双击看看实际裁图

解压可信候选包后双击 **`gallery/index.html`**，无需联网、账号或先装 Python。点击暗底工具台的「示波／采样／标记」会实际改变示意图层。切「旧裁框」时弄坏的是采样图标在工具栏中的裁切，不是那张源图；切回「修复框」则恢复。这个界面是 **浏览器 Canvas**，和目标引擎的运行测试分开。

下方把同一图标的独立 SVG 栅格、旧框和新框并排放大。采样图标的 x 只从 39 调回 32，图集和另两件原型不换。透明棋盘仅用来观察留边。看「触框像素」「与源差异」和不透明区域的 RGB 最大差，可区分裁边、透明抗锯齿和真正的颜色变化。暗底工具台用浅色键面，这里没有主动改 SVG 色值。

- `assets/svg/`：三件可编辑原矢量。改几何、颜色或线宽请从这儿开始，保留 24×24 的定位和留白。
- `assets/atlas-fixed/`：成对使用的正确 `atlas.svg` 与 `frames.json`。旧裁框只供教学，不放进正式项目。
- `assets/png/`：真实导出的透明 24 px/48 px 两档。页面也可选择图标和密度后另存。16/24/32/48 的同屏行用于看缩放是否易认，不表示四套独立手绘像素版。

## 修改后怎么验

用可信源码与 Python 3.12 或 3.13。从源码目录运行，避免覆盖任何旧目录：

```sh
python -B -m hephaestus_atlas build assets/svg examples/recipe-fixed.json FIXED_NEW
python -B -m hephaestus_atlas verify FIXED_NEW
python -B -m hephaestus_atlas restore FIXED_NEW EDITABLE_BACKUP
```

若想复现旧裁框与修复的对照，按 README 中的三条演示命令另生成两个目录和查看页。日常使用只构建正确版本。摘要可核对图集与源字节，但不能代替目标引擎的透明色、过滤与真实运行效果检查。

需要独立便携程序时，在可信源码目录执行：

```sh
python -B tools/portable.py build . Hephaestus.pyz
python -B tools/portable.py install Hephaestus.pyz TRUSTED_SHA256 NEW_INSTALL_DIR
```

把 `TRUSTED_SHA256` 换成可信本地构建打印的摘要或独立核对的值。真实源、项目和工作区放到任何 Git 仓库之外的私有目录；用已安装的 `python -B "/absolute/new-install-dir/Hephaestus.pyz" --help` 开始。可用可信源码的 `python -B tools/portable.py uninstall INSTALL_DIR TRUSTED_SHA256` 只卸载精确专用安装，不删项目数据。无需登录或上传；没有真人审美盲评或节省返工的测量证据。
