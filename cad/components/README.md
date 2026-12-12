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

The [RBE V2.0 assembly](../assemblies/RBE-Board-Assembly.FCStd) uses the
[production substrate](electronics/RBE-Board.FCStd). The four mounting
holes are on an 87.084 × 49.208 mm pattern. Edit `Dimensions.CN2X` and
`Dimensions.CN2Y` in the substrate to move the two XT60 drills and the
linked connector together.

The tray uses the V4 adapter and the RDK X5 board outline. Select the
adapter or board link in **Electronics tray** to adjust its **Seat**.
The board outline omits ports and cooling hardware. Check those on the
installed unit before designing an enclosure.
