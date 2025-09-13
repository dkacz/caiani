# Java Repo Map — InequalityInnovation

- Repo URL: https://github.com/S120/InequalityInnovation
- Vendored at: `vendor/InequalityInnovation`
- Commit hash: `b3265c65993fedce358c681ce567e6beaf27b6f0`
- License note: No top-level LICENSE file found; source headers reference GPL (JABM/JMAB GPL notice).

## Source Layout (level-2)

`src/modelDistribution/` contains the model code. Overview:

```
modelDistribution/
  Main.java
  MainMonteCarlo.java
  StaticValues.java
  agents/
  distributions/
  init/
  mechanism/
  population/
  report/
  simulation/
  strategies/
```

Notes:
- `Main.java` calls `net.sourceforge.jabm.DesktopSimulationManager.main()`.
- `MainMonteCarlo.java` calls `net.sourceforge.jabm.SimulationManager.main()`.

## Libraries (`lib/*.jar`)

- `bsh-2.0b4.jar` — BeanShell scripting.
- `collections-generic-4.01.jar` — GNU Trove/Colt-like generic collections.
- `colt-1.2.0.jar` — Colt scientific libraries.
- `commons-collections-3.2.1.jar` — Apache Commons Collections.
- `commons-collections-testframework-3.2.1.jar` — Test framework for commons-collections.
- `commons-logging-1.1.1.jar` — Apache Commons Logging facade.
- `commons-math3-3.2.jar` — Apache Commons Math.
- `jcommon-1.0.17.jar`, `jfreechart-1.0.14.jar` — Charting.
- `jung-api-2.0.1.jar`, `jung-algorithms-2.0.1.jar` — Graph libraries.
- `log4j-1.2.16.jar` — Logging.
- `spring-core-3.2.3.RELEASE.jar`, `spring-beans-3.2.3.RELEASE.jar`, `spring-aop-3.2.3.RELEASE.jar` — Spring Framework (DI/AOP).

Note: Eclipse `.classpath` references sibling projects `/jmab` and `/jabm` for toolkit classes. These jars are not present under `lib/` in this repo; building locally requires adding JMAB and JABM to the classpath (or using prebuilt jars).

## Spring XML configuration(s)

- Location: `Model/` directory (root of the repo).
  - `Model/mainInnovationDistribution.xml` (default used by runner)
  - `Model/mainInnovationDistributionMC.xml` (Monte Carlo variant)
  - `Model/ale.xml`, `Model/modelInnovationDistribution*.xml`, `Model/reports3.xml` (additional variants)
- Logging config: `resources/log4j.xml`.

## Main Entrypoints

- Default headless runner MAIN: `net.sourceforge.jabm.DesktopSimulationManager`.
- Model-provided mains:
  - `modelDistribution.Main` → calls DesktopSimulationManager.
  - `modelDistribution.MainMonteCarlo` → calls `net.sourceforge.jabm.SimulationManager`.
- Pass Spring config via system property: `-Djabm.config=Model/mainInnovationDistribution.xml`.

## Vendored Deps (commit hashes)

- JABM: https://github.com/S120/jabm
  - Commit: `1d7b1056cb34c276dfed2cf1ae0e5509e0b554f4`
- JMAB: https://github.com/S120/jmab
  - Commit: `52db5bc2dff6cddf81cb10ef6469be062b19ee32`
