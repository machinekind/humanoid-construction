# Mounting references

To see what a component model covers, select its `Body` in FreeCAD and open
the **Data** tab. Under **Component reference**, `Reference` gives the source
of the dimensions, `Frame` the origin and axes, and `Scope` what the model
includes and omits. The RBE substrate records its STEP file in `Source`.

| Component | Origin and mounting geometry |
| --- | --- |
| Damiao actuators | `CaseFrame` marks the housing and `OutputFrame` the rotating output. The bolt patterns are in hidden sketches. Each sketch label gives the thread size and depth. |
| Bearings and universal joint cross | The bore of a bearing lies on the Z axis. The arms of the cross lie on the X and Y axes. |
| Screws and dowel pins | The origin of a screw is under its head, and the shank points towards −Z. A dowel pin starts at the origin and extends towards +Z. |
| Electronics | The RDK X5 has a `MountFrame` at one of its mounting holes. For the RBE board, see [RBE board fit](#rbe-board-fit). Allow room for connectors, cables and cooling. |
| Panel fittings | The origin is at a bottom corner. The model gives the overall size only, so measure the real part before you design its cutout. |

## Actuators

Each actuator file contains a housing (`Body`) and an output flange
(`Rotor`). Link each once per drive. The three locating bores on the
[DM-J4340P-2EC](actuators/DM-J4340P-2EC.FCStd) use
`Dimensions.RegisterDepth`. Its 4 mm default comes from the
[supplier STEP](https://cdn.shopify.com/s/files/1/0696/3832/4277/files/DAMIAO_DM_J4340P_2EC_Motor.stp?v=1779348448).
Check the installed depth before machining a mating boss. Some nominal
bosses project 6 mm. Allow space for plugs and wiring.

## RBE board fit

The models `RBE-Board` and `RBE-Board-design` show a bare board of about
100 × 75 mm. RoboParty's [PCB documentation](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_pcb)
gives 80 × 60 mm. Before you design a carrier, measure your board and the
positions of its mounting holes.
