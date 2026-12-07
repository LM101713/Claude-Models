# Autonomous Exploration Rover

A real, fully autonomous indoor/outdoor exploration rover, built in stages as a reusable robotics
platform. It is designed one engineering milestone at a time.

| Milestone | Status | Document |
|---|---|---|
| 0. Overall architecture | Proposal, awaiting review | [`docs/00-architecture-proposal.md`](docs/00-architecture-proposal.md) |
| 1. Capabilities and performance targets | Not started | |
| 2. Mechanical architecture | Not started | |
| 3. Chassis, suspension, wheels, drivetrain | Not started | |
| 4. Computing and electronics | Not started | |
| 5. Power system | Not started | |
| 6. Autonomous software architecture | Not started | |
| 7. Bill of materials (verified prices) | Not started | |
| 8. CAD and fabrication files | Not started | |
| 9. Subsystem tests | Not started | |
| 10. Integration and autonomous validation | Not started | |

Tools:

- [`analysis/sizing.py`](analysis/sizing.py): first-pass drivetrain, power, stability and cliff-stopping
  calculations. Run it with `python3 rover/analysis/sizing.py`. Every input is tagged VERIFIED or ASSUMPTION.

Nothing here has been built or tested on hardware yet.
