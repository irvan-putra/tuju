#!/bin/sh
# The Android half of the check list, the same way tools/check.sh is the Python and page half.
# One Gradle command, so configuration happens once and any step failing fails the script.
#
#   sh tools/check-android.sh
#
# Needs a JDK 17 and the Android SDK; CI gets both from the emulator workflow.
set -eu

cd "$(dirname "$0")/../android"

./gradlew --no-daemon \
    spotlessCheck \
    :app:jacocoTestCoverageVerification \
    :app:lintDebug \
    :app:assembleDebug
