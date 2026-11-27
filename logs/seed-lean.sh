#!/bin/bash
set -e
cd ~/workspace/goals/contextcon-challenge-8-entry/build/orderloop-lean-memory
for dp in 96b74deb-8eaf-4393-aa50-e5b93d9fcece ea2503c1-a4a9-4313-bc94-b2e3dfdb09f5 05cdb728-496f-4b60-b106-0f7209701548; do
  echo "=== seeding $dp ==="
  ./venv/bin/python scripts/seed_kb.py --datapack "$dp"
done
echo "ALL SEEDED"
