#!/bin/sh
# Mac and Linux: sh .team/run.sh precheck.py --allow Source
# The same as run.cmd on Windows.
PYTHONDONTWRITEBYTECODE=1
export PYTHONDONTWRITEBYTECODE
if [ $# -eq 0 ]; then
  echo "Name a script, like: sh .team/run.sh usage.py"
  exit 2
fi
base=$(cd "$(dirname "$0")" && pwd) || exit 1
for runner in python3 python; do
  if "$runner" -c "import sys; sys.exit(sys.version_info < (3, 9))" >/dev/null 2>&1; then
    [ "$1" = "-m" ] && exec "$runner" "$@"
    script=$1
    shift
    exec "$runner" "$base/$script" "$@"
  fi
done
echo "No Python 3.9 or newer was found on this computer."
exit 1
