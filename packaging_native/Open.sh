#!/bin/sh
cd "$(dirname "$0")" || exit 1
./runtime/Auditor "$@"
status=$?
if [ "$status" != 0 ] && [ "$status" != 130 ] && [ "$#" = 0 ]; then
  message="Startup failed. Extract the full archive and check runtime/Auditor permissions. 启动失败，请完整解压并检查执行权限。"
  echo "$message" >&2
  if command -v zenity >/dev/null; then zenity --error --text="$message"; fi
fi
exit "$status"
