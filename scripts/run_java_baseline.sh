#!/usr/bin/env bash
set -euo pipefail

# Paths relative to repo root
JAVA_DIR="vendor/InequalityInnovation"
SRC_DIR="$JAVA_DIR/src"
LIB_DIR="$JAVA_DIR/lib"
BUILD_DIR="$JAVA_DIR/build"
OUT_DIR="java_baseline_out"

# Defaults (adjust after T1)
MAIN="${MAIN:-net.sourceforge.jabm.DesktopSimulationManager}"
# Set to one of the Spring XML files under Model/. Use a direct model file
# to avoid case-sensitive import issues in mainInnovationDistribution*.xml
CONFIG_PATH="${CONFIG_PATH:-Model/modelInnovationDistribution3.xml}"

mkdir -p "$BUILD_DIR" "$OUT_DIR"

# Compile all sources against jars in lib/
CLASSPATH=$(printf ":%s" "$LIB_DIR"/*.jar); CLASSPATH="${CLASSPATH:1}"
find "$SRC_DIR" -name "*.java" > "$BUILD_DIR/sources.txt"
javac -d "$BUILD_DIR" -cp "$CLASSPATH" @"$BUILD_DIR/sources.txt"

# Run headless, with Spring DI config for JMAB/JABM
pushd "$JAVA_DIR" >/dev/null
java -Djava.awt.headless=true -Djabm.config="$CONFIG_PATH" -cp "build:lib/*" "$MAIN" || true
popd >/dev/null

# Collect any outputs produced by the Java model (adjust paths as known)
# Example: copy data/ or results/ if present
if [ -d "$JAVA_DIR/data" ]; then
  cp -R "$JAVA_DIR/data" "$OUT_DIR/"
fi

echo "[OK] Java smoke run attempted. Check $OUT_DIR for outputs."
