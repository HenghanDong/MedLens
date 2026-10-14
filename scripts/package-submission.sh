#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p artifacts
git archive --format=zip --prefix=medlens/ --output=artifacts/medlens-submission.zip HEAD
printf 'Created artifacts/medlens-submission.zip from the committed source snapshot.\n'
