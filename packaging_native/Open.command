#!/bin/bash
cd "$(dirname "$0")" || exit 1
./runtime/Auditor "$@"
status=$?
if [ "$status" != 0 ] && [ "$status" != 130 ] && [ "$#" = 0 ]; then
  /usr/bin/osascript -e 'display alert "AI Privacy Auditor" message "Startup failed. Extract the entire archive for your Mac and keep runtime beside Open.command. See Terminal for details. 启动失败，请完整解压适合本机的版本，保留 runtime 文件夹并查看终端提示。" as critical'
fi
exit "$status"
