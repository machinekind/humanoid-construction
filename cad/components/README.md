# Mounting references

To see what a component model covers, select its `Body` in FreeCAD and open
the **Data** tab. Under **Component reference**, `Reference` gives the source
of the dimensions, `Frame` the origin and axes, and `Scope` what the model
includes and omits. The two RBE boards are imported from RoboParty files and
have a `Source` property instead.

| Component | Origin and mounting geometry |
| --- | --- |
| Damiao actuators | `CaseFrame` marks the housing and `OutputFrame` the rotating output. The bolt patterns are in hidden sketches. Each sketch label gives the thread size and depth. |
| Bearings and universal joint cross | The bore of a bearing lies on the Z axis. The arms of the cross lie on the X and Y axes. |
| Screws and dowel pins | The origin of a screw is under its head, and the shank points towards −Z. A dowel pin starts at the origin and extends towards +Z. |
| Electronics | The RDK X5 has a `MountFrame` at one of its mounting holes. For the RBE board, see [RBE board fit](#rbe-board-fit). Allow room for connectors, cables and cooling. |
| Panel fittings | The origin is at a bottom corner. The model gives the overall size only, so measure the real part before you design its cutout. |

The actuator models omit plugs and cables, so allow room for them. The
cylindrical housing of the DM-J4340P-2EC overlaps arm links and shoulder
brackets in their original assembly positions. Check a reported clash there
against the actual housing profile before changing a part. Take the mass and
inertia of a motor from the manufacturer's data or measure them.

## RBE board fit

The models `RBE-Board` and `RBE-Board-design` show a bare board of about
100 × 75 mm. RoboParty's [PCB documentation](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_pcb)
gives 80 × 60 mm. Before you design a carrier, measure your board and the
positions of its mounting holes.
