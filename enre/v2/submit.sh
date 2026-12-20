#!/bin/sh
set -eu
# Configure enre-judge in the submitter's SSH config. Never accept an unknown host key.
exec ssh -T -o ClearAllForwardings=yes -o ForwardAgent=no -o StrictHostKeyChecking=yes enre-judge < "$1"
