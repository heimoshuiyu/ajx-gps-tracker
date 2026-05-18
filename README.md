# ajx-gps-tracker

一个 [skills.sh](https://skills.sh) 技能，用于查询 [安捷星 GPS 车辆管理系统](http://gps.cn126.net)（cn126.net）。

AI 编码助手安装此技能后，可以直接通过自然语言查询车辆的实时位置、地址、状态和历史轨迹。

## 安装

```bash
npx skills add heimoshuiyu/ajx-gps-tracker
```

## 功能

- **实时定位** — 查询任意车辆的当前位置、地址、速度、点火状态
- **车队总览** — 查看所有车辆的在线/离线/行驶/停靠统计
- **历史轨迹** — 查询指定时间段内车辆的行驶轨迹和里程
- **模糊搜索** — 按车牌关键词搜索车辆（忽略空格和横杠）
- **最近车辆** — 查找距离指定坐标最近的车辆
- **零依赖** — 纯 Python 标准库实现，无需 pip install
- **多 Agent 支持** — 兼容 Claude Code、OpenCode、Cursor、Codex 等 50+ 编码助手

## 配置

通过环境变量设置安捷星 GPS 系统的账号密码：

```bash
export AJX_GPS_USER="你的用户名"
export AJX_GPS_PASS="你的密码"
```

也可以在脚本同目录下创建 `.env` 文件：

```
AJX_GPS_USER=你的用户名
AJX_GPS_PASS=你的密码
```

## 使用示例

安装后，你的 AI 助手可以直接回答这些问题：

- "京A12345 现在在哪里？"
- "现在有几辆车在线？"
- "离珠海最近的车是哪辆？"
- "浙B88026 今天上午去了哪里？"

## API 接口

技能封装了安捷星系统的以下 API：

| 接口 | 方法 | 用途 |
|------|------|------|
| `login.asp` | POST | 登录认证 |
| `getpostd.asp` | GET | 批量实时定位 |
| `getposinfo.asp` | GET | 单车详情（含地址） |
| `gettrack.asp` | GET | 历史轨迹查询 |

认证方式为 Cookie（`ASPSESSIONID` + `lstask`），脚本自动管理会话。

## License

MIT
