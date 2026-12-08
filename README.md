# Czesio mechanical design

Czesio is a humanoid robot based on the RoboParty ROBOTO_ORIGIN V2.0. This
repository holds its mechanical design as FreeCAD models: the robot's parts,
simplified models of purchased components, the calibration fixtures,
assemblies of the whole robot, the chest, the arms and the RBE board, and
drawings of the CNC parts.

The models give shape and position. The drawings add the threads and
tolerances of the CNC parts. Quantities, materials and assembly steps are in
RoboParty's documents, linked below.

## Getting started

Install Git LFS and FreeCAD. The library is tested with FreeCAD 1.1.4. Then
download the model files from the root of your clone:

```sh
git lfs install --local
git lfs pull
```

Find a part in the [catalog](cad/README.md) or an assembly in the
[assembly index](cad/assemblies/README.md) and open its `.FCStd` file in
FreeCAD. Open assemblies and drawings inside your clone, because they link
to the part files.

## Common tasks

| Task | Where to look |
| --- | --- |
| Find the model for a RoboParty SolidWorks file | The [filename cross-reference](cad/solidworks-index.csv) gives the local part number. |
| Change a part | [Choose the right model](cad/migration.md#choosing-a-model), then follow [Adapting a part](cad/migration.md#adapting-a-part). |
| Design a mount for a purchased component | The [mounting references](cad/components/README.md) describe the origin, hole patterns and limits of each model. |
| Read or update the drawing of a CNC part | The [catalog](cad/README.md) links each drawing next to its part. [CNC drawings](cad/drawings/README.md) says what follows the model and what to check after a change. |
| Order a CNC part made to the RoboParty design | Use the drawing and bill of materials in the [CNC production package](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/02_Manufacturing/CNC_Machining). Our part numbers are the drawing numbers. |
| See how parts fit together | Open the [assemblies](cad/assemblies/README.md) of the robot, the chest and the arms. For the assembly steps, read the RoboParty [assembly manual](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/00_Docs/安装手册_0428.pdf) (PDF, in Chinese). |
| Set up a Damiao motor on the bench | Follow the [Damiao motor setup guide](docs/damiao-motor-setup/README.md). |

The [hardware notice](cad/NOTICE.md) gives the RoboParty revision and the
licence of the models.
