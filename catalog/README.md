# Snapshot 公开素材库

[浏览仓库](https://github.com/Maxwilldoit/Pets) · [下载素材包](https://github.com/Maxwilldoit/Pets/releases/tag/snapshot-assets-v1) · [机器可读目录](../catalog.json) · [Flow 视频动作提示词](../docs/flow-video-prompts.md)

这里维护 Snapshot 可下载的桌宠素材：**目录、预览图与动作清单进 Git，供应用下载的 GIF / WebM ZIP 放在 GitHub Releases**。原始 ZIP 同时保存在 [`sources/archives/`](../sources/archives/)，桌面端宠物包保存在 [`pets/`](../pets/)。应用按需下载，安装包无需携带全部素材。当前目录包含 13 套素材。

在 Snapshot「桌面伴侣 → 素材库」中浏览并导入。也可从 Release 下载 ZIP，再拖进「桌面伴侣」页。导入后素材保存在应用数据目录；同一只从库里重新导入会更新素材并保留自定义名字。

| 素材 | 预览 | 特点 |
|---|---|---|
| 玛奇玛 · 像素 | <img src="previews/makima-pixel.png" width="72" alt="玛奇玛"> | 透明像素风 GIF、行走、神社结印、勾手唤来、轻抿咖啡、翻阅案卷、轻晃棒棒糖等 11 款原著向日常动作与 6 款站立碰撞回应 |
| 玛奇玛（视频版） | <img src="previews/makima-video.png" width="72" alt="玛奇玛视频版"> | 高清透明 WebM、行走、神社结印、勾手唤来、轻抿咖啡、翻阅案卷、轻晃棒棒糖等 11 款原著向日常动作与 6 款站立碰撞回应 |
| 山田 · 店员 | <img src="previews/yamada-clerk.png" width="72" alt="山田店员"> | 店员与日常装扮 |
| 山田 · 店员（视频版） | <img src="previews/yamada-clerk-video.png" width="72" alt="山田店员视频版"> | 高清透明 WebM、行走、扫码收银、双手递小票、盘点货单、热罐咖啡贴脸等 12 款店员日常动作与 4 款站立碰撞回应 |
| 山田 · 像素 | <img src="previews/yamada-pixel.png" width="72" alt="山田"> | 日常动作、坐下休息 |
| 山田（视频版） | <img src="previews/yamada-video.png" width="72" alt="山田视频版"> | 高清透明 WebM、行走、酷饮黑咖啡、单耳听歌律动、拎皮衣领、勾手眨眼等 12 款私服日常动作与 4 款站立碰撞回应 |
| Clawd | <img src="previews/clawd.png" width="72" alt="Clawd"> | 工作、成功、报错、睡觉 |
| Clawd · 圣诞 | <img src="previews/clawd-xmas.png" width="72" alt="Clawd圣诞版"> | 戴圣诞帽的小螃蟹，含左右行走、拆礼物、摇铃铛、接雪花、点亮圣诞树、敲键盘、欢呼与碰撞撒雪等 21 款像素动作 |
| 纳什 · 初版 | <img src="previews/nashor-v1.png" width="72" alt="纳什初版"> | 展示、升星、胜利 |
| 纳什 · 进阶 | <img src="previews/nashor-v2.png" width="72" alt="纳什进阶"> | 钻地、连招、胜利 |
| Hoop 23 | <img src="previews/hoop-23.png" width="72" alt="Hoop 23"> | 运球、后仰、扣篮 |
| Hoop 23（视频版） | <img src="previews/hoop-23-video.png" width="72" alt="Hoop 23视频版"> | 高清透明 WebM、运球推进、体前胯下变向、指尖转球、后仰假动作、背后绕球等 12 款篮球动作与 4 款站立碰撞回应 |
| 大肥鱼 | <img src="previews/dsh-pet-whale.png" width="72" alt="大肥鱼"> | 百余段透明 WebM、点击逗弄、拖拽抛掷、弹弓发射、哄睡/叫醒与随机动作（形象遵循 CC BY-NC-SA 4.0 非商业许可，源自 [PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet)，原型 `@上善无形`，设计 `@ZipZipPipe`） |

## 格式与下载

根目录的 `catalog.json` 使用 `version: 1`，`assets` 每项包含：稳定 `id`、显示名、简介、标签、素材 `version`、Release 文件名 `file`、`sizeBytes`、`sha256`、`downloadUrl`、`previewUrl`、`licenseStatus`。`sourceSha256` 记录构建用原包的校验值，便于追溯。

- ZIP 仅含 GIF / WebM、根级 `pet.json` 和 `ASSET-LICENSE.txt`；不带应用设置、凭证或生成用中间素材。
- 应用只从本仓库的目录和 Release 读取，限制包大小为 100 MB，核对实际字节数和 SHA-256 后再导入。
- 下载失败或校验失败可以重试。导入后的宠物离线可用。
- 本目录的 `pet.json` 是 **Snapshot 的事件/锚点格式**。`pets/<id>/pet.json` 是本仓库 Electron 桌面端的格式，两者有各自的读取入口；本版在线导入入口位于 Snapshot。

## 给素材作者：按事件设计动作

推荐先画待机、工作中、休息、成功、失败，再按主题细分。动作短、含义清楚比每个事件各画一套更有用。没有合适动作的事件可以不映射；当前部分角色未提供失败或录制中的专用动作。

| 触发 | 清单键 | 适合的动作 |
|---|---|---|
| 截图完成 / 失败 | `capture.success` / `capture.failure` | 挥手、举相机 / 疑惑、失落 |
| 开始 / 停止 / 录制失败 | `recording.started` / `recording.stopped` / `recording.failure` | 准备、庆祝 / 报错 |
| 润色完成 / 失败 | `polish.success` / `polish.failure` | 点头、亮灯 / 疑惑 |
| 手动暂停 / 恢复快捷键 | `shortcuts.paused` / `shortcuts.resumed` | 打盹 / 醒来、招手 |
| 持续录制中 | `states.recording` | 敲键盘、思考、安静工作 |
| 持续手动暂停 | `states.shortcuts-paused` | 睡觉、坐下休息 |

`events` 是约 2.6 秒的一次性反馈，`states` 在状态持续期间循环播放。优先级为手动暂停 > 录制中 > 一次性反馈 > 点击或拖动 > 待机。暂停状态来自用户手动开关。

根级 `pet.json` 示例（路径必须是包内真实的 GIF）：

```json
{
  "version": 1,
  "base": { "width": 256, "height": 256, "anchor": [128, 240] },
  "animations": {
    "idle.gif": { "anchor": [128, 240] },
    "feedback/success.gif": { "anchor": [128, 240] },
    "feedback/working.gif": { "anchor": [128, 240] },
    "feedback/sleeping.gif": { "anchor": [128, 240] }
  },
  "events": { "capture.success": "feedback/success.gif", "polish.success": "feedback/success.gif" },
  "states": { "recording": "feedback/working.gif", "shortcuts-paused": "feedback/sleeping.gif" }
}
```

锚点表示脚底位置，单位是 GIF 像素。大画布动作应给单独锚点，动作切换时人物保持原来的比例与位置。Hoop 23 的发布包保留原始锚点。横穿宽画布的走路素材在构建时转换为与待机同画布的原地走。

Snapshot 会从点击轮播中排除事件专用 GIF。本库把反馈动作复制到 `feedback/` 再映射，因此原动作仍可通过点击预览。实际例子见 [manifests/](manifests/)；高清透明 WebM 视频角色的 Google Flow 生成参数、机位铁律与全量提示词见 [docs/flow-video-prompts.md](../docs/flow-video-prompts.md)。完整协议也见 [Snapshot 使用说明](https://github.com/Maxwilldoit/Snapshot/blob/cursor/pet-animation-window-3f1f/README.zh-CN.md)。

## 维护与发布

1. 在 `sources.json` 明确列出本次允许发布的原 ZIP、显示信息及动作映射。构建脚本仅处理清单列出的文件。
2. 准备 Python 3.10+；构建 GIF 预览和走路归一化时再安装 Pillow 10+。WebM 素材原样复制，其 144 × 144 预览图随仓库保存。使用仓库保存的原 ZIP，运行：

   ```sh
   python -m pip install Pillow
   python scripts/build-snapshot-library.py --source-dir sources/archives
   python scripts/build-snapshot-library.py --check --archives
   ```

   只更新一份条目、避免重算其他 GIF 时，给两条命令都加 `--only <素材 id>`，例如：

   ```sh
   python scripts/build-snapshot-library.py --source-dir sources/archives --only dsh-pet-whale
   python scripts/build-snapshot-library.py --check --archives --only dsh-pet-whale
   ```

3. 检查 `catalog/previews/`、`catalog/manifests/`、生成的目录和 `dist/snapshot-assets-v1/`。包中自动写入 `ASSET-LICENSE.txt`；发布前确认适用许可和公开范围。
4. 在对应 tag 的 GitHub Release 上传生成的 ZIP 和 `SHA256SUMS.txt`。发布后下载核对，再提交或更新目录供应用发现。新版本应使用新的素材版本号/Release tag，不要覆盖旧版本文件。
5. 提交目录、预览、清单、脚本与 `sources/archives/` 中的原包；生成的 `dist/` 不进 Git。CI 运行不依赖原包的 `--check`。

固定 ZIP 时间戳和文件排序使同一工具版本的构建可复现。换 Pillow 版本重新编码走路 GIF 时，哈希可能变化，需要按新素材版本发布。

## 素材许可

除另有声明外，目录素材标记为「未单独声明素材许可」。公开下载不等于授予开放许可或商业使用许可；此说明没有替任何角色、品牌或素材权利人作出授权。代码许可与素材许可分别管理。后续贡献应附上作者、来源和明确的适用许可。
