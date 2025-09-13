Java Headless Runner
====================

This repo includes a headless harness to compile and run the Java baseline from `vendor/InequalityInnovation` without the GUI.

How to run locally
------------------
- Requirements: JDK 8 or 11 (`java`, `javac` in PATH)
- Command: `bash scripts/run_java_baseline.sh`

Configuration
-------------
- `MAIN` (env var): defaults to `net.sourceforge.jabm.DesktopSimulationManager`.
  - The vendored repo also provides `modelDistribution.Main` (calls DesktopSimulationManager) and `modelDistribution.MainMonteCarlo` (calls `SimulationManager`). You can set `MAIN=modelDistribution.Main` if preferred.
- `CONFIG_PATH` (env var): path to the Spring XML that wires the model.
  - Default: `Model/modelInnovationDistribution3.xml` (under `vendor/InequalityInnovation/`).
  - Other available configs include: `Model/ale.xml`, `Model/mainInnovationDistributionMC.xml`, and variants under `Model/`.

Notes
-----
- JMAB/JABM use Spring DI and read the model configuration via the `jabm.config` system property, e.g.:
  `java -Djabm.config=Model/mainInnovationDistribution.xml -cp build:lib/* net.sourceforge.jabm.DesktopSimulationManager`
- This pattern follows the benchmark repo’s documented invocation.

CI Workflow
-----------
- GitHub Actions workflow `.github/workflows/java-baseline.yml` runs the headless script on `ubuntu-latest` with Temurin JDK 8 and uploads any outputs to the `java_baseline_out` artifact.
