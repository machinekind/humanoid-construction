# Purchased components

Each drive consists of a stationary housing and a rotating output.
The two models represent one purchased unit. Use the housing to design
the fixed mount and the output to design the moving link.

| Drive | Fixed mount | Moving link |
| --- | --- | --- |
| Damiao J10010L | [Housing](actuators/DM-J10010L-2EC-Housing.scprt) | [Output](actuators/DM-J10010L-2EC-Output.scprt) |
| Damiao J4340P | [Housing](actuators/DM-J4340P-2EC-Housing.scprt) | [Output](actuators/DM-J4340P-2EC-Output.scprt) |

The drive parameters include the mounting circle diameters, bore sizes and
flange dimensions. Verify the thread specification and engagement depth
against the supplier drawing before machining a mating part.

- [Bearings](bearings/) include both halves of the G8 spherical bearing. The outer ring sits in the rod and the ball moves with the joint.
- [Fasteners](fasteners/) are stocked sizes. Select a different size to change the screw length.
- [Panel components](panel/) show the space for the switches, connector and handle.
- [RBE board](electronics/RBE-V2.scasm) includes mounted packages for clearance checks.

Simplified envelopes omit internal construction. Materials marked “estimate”
give approximate masses. See [component sources](../NOTICE.md#library-components)
for supplier data and redistribution terms.

## Mounting details

The [J4340P output](actuators/DM-J4340P-2EC-Output.scprt) has two
configurations. **Standard** uses the 4 mm locating depth from the
[supplier model](https://cdn.shopify.com/s/files/1/0696/3832/4277/files/DAMIAO_DM_J4340P_2EC_Motor.stp?v=1779348448).
**Kit** allows 6 mm for the bosses on RB000153, RB000166 and RB000179.
Check the physical flange before relying on that extra depth.

The [J10010L drawing](https://github.com/dmBots/DM-J10010L-2EC/blob/master/drawings/2d/DM-J10010L-2EC-2D-20261210.pdf)
specifies 5 mm of thread on both M4 case faces and on the M5 output.
The plain bore in the STEP extends beyond the thread.

The [RBE substrate](electronics/RBE-Board.scprt) uses the centre of its
four mounting holes on the underside as the origin. The [PCB carrier](../parts/roboto/printed/PCB-Carrier.scprt)
has an 87.084 × 49.208 mm mounting pattern. The carrier sketch controls
the holes in the printed part. Changes to the board require a separate
review of the carrier, screw positions and connector clearances.
