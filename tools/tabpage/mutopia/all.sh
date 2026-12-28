#!/bin/bash
# build, test and publish the pieces named. Every heavy step waits for /tmp/heavy.lock, so only one heavy job
# runs on the machine at a time; a browser killed for memory is tried again.
cd "$(dirname "$0")"
for s in "$@"; do
  flock /tmp/heavy.lock python3 build.py $s 2>&1 | grep -E "^==" 
  [ -f /home/claude/mutopia/out/$s/page.html ] || continue
  for try in 1 2 3 4; do flock /tmp/light.lock python3 pagetest.py $s --shot > /tmp/pt.out 2>/tmp/pt.err && break; sleep 8; done
  python3 -c "
import json
r=json.load(open('/home/claude/mutopia/out/$s/pagetest.json'))
print('   page test', 'OK' if r['ok'] else 'FAIL', r['errors'][:2], r['failed'][:2], 'bars', r['bars'], 'notes', r['notes'])"
  python3 publish.py $s 2>&1 | grep -v index.json
done
