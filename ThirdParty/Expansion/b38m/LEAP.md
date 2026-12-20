# 737-8 · CFM LEAP-1B

`leap1b.py` 是本项目原创的外观几何源，沿用 Winglight 的 GPL-2.0-only 许可。函数 `engines(4.82, -1.70, 13.00 - 39.47/2)` 以米为单位，坐标依次为右、上、后。左右风扇同向，转动部分为编号 6，金属进气唇为编号 8，标有 `cowling` 的表面供上层涂装映射。吊架、整机基准与涂装由机型脚本处理。

## 尺寸依据

- [Boeing D6-38A004，Rev K，2025 年 7 月](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/737MAX_RevK.pdf)，§2.2.2，印刷页 2-10。737-8 的发动机轴线到机身中心线横向距离 4.82 m，进气口距机头 13.00 m。图注明机场规划图精度约为 ±6 in。高度站位及以下短舱细节均有估算。
- [CFM International，LEAP 产品手册，2017 年 6 月，存档版](https://web.archive.org/web/20180404201904/https://www.cfmaeroengines.com/wp-content/uploads/2017/09/Brochure_LEAPfiches_2017.pdf)，PDF 第 20 页。LEAP-1B 风扇公称直径 69 in，风扇、增压级和高压压气机级数分别是 1、3、10。建模取 [公开规格表](https://en.wikipedia.org/wiki/CFM_International_LEAP#Specifications) 列出的约 1.76 m。18 片叶片按实机正面照片复核。
- [EASA E.115，Issue 09，2026 年 3 月 23 日](https://www.easa.europa.eu/en/downloads/20810/en)，§III.2、III.4，印刷页 6。3.147 m 指风扇机匣前法兰到涡轮后机架后法兰的距离。模型进气唇到尾锥末端约 5.24 m，使用的是另一对测量端点。

## 实机外观参考

仅参考轮廓、叶片和边缘布局。以下照片与厂家资料均未嵌入模型或再分发。

- [TUI 737 MAX 8 G-TUMH 正面](https://commons.wikimedia.org/wiki/File:CFMI_LEAP-1B_on_a_TUI_Airways_Boeing_737_MAX_8_(G-TUMH)_at_Bristol_Airport,_July_2024.jpg)用于进气内壁、旋锥、叶片弯曲和数量。
- [737-8 MAX 侧面](https://commons.wikimedia.org/wiki/File:CFMI_LEAP_1B_engine_from_a_Boeing_737-8_MAX.jpg)与[喷口局部](https://commons.wikimedia.org/wiki/File:CFM_LEAP-1B_engine_side_view.jpg)用于锯齿、金属喷管、尾锥和外罩比例。

## 近似与验证

从规划图与照片估计短舱主体最大外宽 2.48 m、高 2.374 m，内侧小翼另计。风扇出口外罩每半边 8 个外伸锯齿，齿谷和齿尖离进气唇约 3.535 m、3.772 m，上下各留一个接合区。叶片扭转和截面、安装高度、喷管内壁、外罩轮廓及锯齿细部均为视觉近似。风扇后设置深色遮挡面，未建模内部压气机、燃烧室、涡轮和反推作动机构。不能据此推断真实转速、流场、制造精度或逐架飞机的改装状态。

以项目的 `convert_models.mesh(objects, 'generic')` 单独检验，双台发动机共 85,976 个三角形。验证了所有法线为单位向量、顶点数值有限、风扇径向最大值为 0.88 m 且绕指定中心旋转。按几何位置匹配两侧网格，所有有向边都有对应反向边，未发现重复有向边。另做了前、斜前、侧、斜后四个方向的静态外形检查。以上检查仅针对独立发动机网格。
