# Mechanical designs

[**Czesio**](robots/Czesio.scasm) is the workshop build.
[**RoboParty ROBOTO_ORIGIN**](robots/Roboto-V2.scasm) is the reference robot.
Both assemblies end at the shoulders. Left and right are the robot’s own.
The floor origin lies between the ankle axes. X points forward, Y left and Z up.

Keep the `cad` directory together. SolidCraft resolves links relative to each
assembly or drawing. A repository ZIP includes all the CAD files.

## Robot assemblies

| Mechanism | Czesio | RoboParty | Parts and drawings |
| --- | --- | --- | --- |
| Torso and shoulders | [Torso](assemblies/torso/Czesio-Torso.scasm) | [Torso](assemblies/torso/Roboto-Torso.scasm) | [Torso](drawings/README.md#torso) |
| Arms | [Left](assemblies/arms/Czesio-Left-Arm.scasm) · [Right](assemblies/arms/Czesio-Right-Arm.scasm) | [Left](assemblies/arms/Roboto-Left-Arm.scasm) · [Right](assemblies/arms/Roboto-Right-Arm.scasm) | [Arms](drawings/README.md#arms) |
| Waist and hips | [Pelvis](assemblies/pelvis/Czesio-Pelvis.scasm) | [Pelvis](assemblies/pelvis/Roboto-Pelvis.scasm) | [Pelvis](drawings/README.md#pelvis) |
| Legs and feet | [Left](assemblies/legs/Czesio-Left-Leg.scasm) · [Right](assemblies/legs/Czesio-Right-Leg.scasm) | [Left](assemblies/legs/Roboto-Left-Leg.scasm) · [Right](assemblies/legs/Roboto-Right-Leg.scasm) | [Legs](drawings/README.md#legs) |

Use **Drive Joints** to move a joint or inspect the two ankle linkages.
The travel limits come from the [RoboParty URDF](https://github.com/Roboparty/roboto_origin/blob/main/modules/rpo_hardware/V2.0/roboto_origin_mechanic/03_URDF/urdf/roboto_origin.urdf).
Check clearances and cable travel separately. The [wiring and fittings](parts/czesio/)
follow individual links and show the cable routing in the standing pose.

## Changing a part

Find the part by its name or number in **Browser**. The [drawing index](drawings/)
pairs each machined part with its sheet and lists its editable dimensions.
Both robots use the same part files. To change one build only, copy the part
and replace its link in that build’s subassembly first.

After saving a part, load the changed links in each parent subassembly,
save it, then load the changes in the robot. Reopen the drawing to review
the affected dimensions. Rigid mounts retain their positions when a hole
pattern changes. Check the mating part and relocate its fasteners as needed.

## Other designs

- [Purchased components](components/) include drives, bearings, fasteners and the populated RBE board.
- [Printed parts](parts/roboto/printed/) and [shared parts](parts/shared/) include the PCB carrier, cable guides and shoe pad.
- [Workshop equipment](workshop/) includes the crane and joint calibration fixtures.
- [Design references](parts/roboto/reference/) preserve alternate geometry and layout sketches outside the installed assemblies.
- [Source filenames and part numbers](solidworks-index.csv) · [Hardware sources and licences](NOTICE.md)
