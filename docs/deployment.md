# Local deployment / 本地部署

[Portable builds without system Python · 免装 Python 便携版](portable.md)

[中文操作](#中文操作)

## Docker Compose

Extract the release into a private folder. From that folder run the following in Terminal or PowerShell with Docker Compose v2 and Linux containers running.

```sh
docker compose up -d --build --wait
docker compose ps
```

Open [the local workspace](http://127.0.0.1:8769/) and run the built-in demo. The first build downloads Python, OS libraries and Chromium. No host Python, Chrome or model is required. No cloud AI credentials are used. Stop with `docker compose down`. To update, rebuild from the new release using the **same Compose project name**. Keep the folder name stable or use the same `-p` name for every command.

- If port 8769 is occupied, set `AUDITOR_PORT=18769` in a local `.env` file before starting and open [port 18769](http://127.0.0.1:18769/). Do not expose this unauthenticated app on the LAN or internet.
- The named volume `history` stores manually saved reports under `/app/reports`. It survives container replacement and normal shutdown. Removing volumes deletes history. Export important reports first. Docker history is separate from native history. Neither includes AI suggestions. Database encryption is optional. Exported reports contain unencrypted policy text.
- Docker Desktop uses `host.docker.internal:11434` for optional host Ollama. On Linux Engine use `docker compose -f compose.yaml -f compose.linux.yaml up -d --build --wait` to add a host gateway. Loopback-only Ollama may remain unreachable. Use the native launcher for local AI in that case. Keep the model service private. Connection tests read the model list. Only requested excerpts are sent for inference.
- The browser runs as an unprivileged user with Chromium sandboxing. The [Playwright seccomp profile](https://playwright.dev/python/docs/docker) permits browser namespaces. If blocked by host policy, use native mode. Do not run privileged or disable the sandbox. Only visit public sites you are authorized to review.
- Check `docker compose logs --tail 50 auditor` for startup problems. The health endpoint checks HTTP availability. The built-in demo also exercises Chromium. Existing users should export reports before changing deployment method.

## Native launchers

On macOS or Windows, extract the release and double-click `Start.command` or `Start.bat` if your system permits it. Linux users can run `bash start.sh`. Install Python 3.13 first. The launcher installs dependencies on first use, checks sandboxed Chrome and opens the workspace when ready. If 8769 is busy, use the address printed in the terminal. Keep the terminal open. Use `--no-browser` to skip opening the tab or `--check` for setup and diagnostics only. A Chrome warning allows PDF-only use. Local AI is optional.

Chrome is required for website scans and the demo. From the extracted directory run `bash Start.command` on macOS, `bash start.sh` on Linux or `.\Start.bat` in Windows PowerShell. Append `--check` for dependency checks only. First launch downloads dependencies to a project-local virtual environment. Stop with Ctrl+C. Use a fresh environment on each OS. Windows PDF extraction uses a subprocess with the same wall timeout, size and page limits. Only Unix adds a CPU time limit.

## 中文操作

在 Mac 或 Windows 启动 Docker Desktop，使用 Linux 容器。Linux 也可使用 Docker Engine 和 Compose v2。解压发布包，在项目目录运行以下命令。

```sh
docker compose up -d --build --wait
```

打开[本机工作台](http://127.0.0.1:8769/)，运行内置示例验证浏览器。首次构建需要联网下载依赖，宿主机无需另装 Python、Chrome 或 AI 模型。停止使用 `docker compose down`。若原生版已占用端口，在项目的本地 `.env` 文件设置 `AUDITOR_PORT=18769`，改用[备用端口](http://127.0.0.1:18769/)。

- 历史记录默认以明文写入 Docker 数据卷。普通停止或重建保留数据，删除卷会丢失历史。升级时请沿用相同目录名或相同的 Compose 项目名。原生版和容器版的历史相互独立，请提前导出重要报告。
- 可选本地 AI 通过宿主机 Ollama 运行。Linux Engine 可执行 `docker compose -f compose.yaml -f compose.linux.yaml up -d --build --wait`。若 Ollama 只监听宿主机回环地址而容器无法连接，请使用原生版。无需将模型端口公开到局域网或互联网。
- 服务仅供个人本机使用，没有账号验证。容器使用非管理员账户和浏览器沙箱。若系统禁止浏览器所需的隔离机制，请改用原生版。仅访问已获授权的公开站点。
安装 Python 3.13，解压后在系统允许时双击 Mac 的 `Start.command` 或 Windows 的 `Start.bat`。Linux 执行 `bash start.sh`。首次启动需联网安装依赖，随后检测 Chrome 沙箱并自动打开工作台。端口被占用时以终端打印的地址为准。保持终端开启，按 Ctrl+C 停止。追加 `--no-browser` 可关闭自动打开网页，`--check` 只安装依赖并检测环境。没有 Chrome 仍可分析 PDF。首次引导可跳过，也可从「快速入门」重新打开。无需安装模型。

- 原生启动需 Python 3.13，网站观测和示例另需 Chrome。macOS 运行 `bash Start.command`，Linux 运行 `bash start.sh`，Windows 在 PowerShell 运行 `.\Start.bat`。追加 `--check` 可只检查依赖。Windows 保留 PDF 独立进程、超时、文件大小和页数限制，额外的 CPU 时间限制仅适用于 Unix。
