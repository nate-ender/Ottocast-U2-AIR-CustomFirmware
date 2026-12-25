#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
for name in test_package.py test_call.py test_tuning.py test_terminal.py; do
    python3 "tests/$name"
done
node tests/test_tuning_ui.js
for f in overlay/ota/www/js/lydiag-*.js; do node --check "$f"; done
for f in overlay/app/lydiag overlay/app/lydiag-*.sh overlay/app/lydiag-terminal overlay/app/lydiag-tuning overlay/ota/www/cgi-bin/*.cgi; do sh -n "$f"; done
