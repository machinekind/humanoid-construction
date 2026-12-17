# RoboParty ROBOTO_ORIGIN V2.0

Open [Roboto.FCStd](cad/assemblies/Roboto.FCStd) for the complete mechanical
assembly in FreeCAD. The [assembly guide](cad/assemblies/README.md) shows
where to move a joint, change a mount or add a part. The model uses the
V1.1.3 kit and the released V2.0 manufacturing geometry as its baseline.

## Getting started

Install Git LFS and FreeCAD. The library is tested with FreeCAD 1.1.4. Then
download the model files from the root of your clone:

```sh
git lfs install --local
git lfs pull
```

Open files inside the clone so that FreeCAD can resolve the links between
the [parts](cad/README.md), assemblies and drawings.

## Common tasks

| Task | Where to look |
| --- | --- |
| Inspect the Czesio build | Open [Czesio.FCStd](cad/assemblies/Czesio.FCStd) for the standing robot with its wiring, colours and decals. See [posing Czesio](cad/assemblies/README.md#czesio) before moving a joint. |
| View Czesio on the workshop crane | Open the [Blender scene](lab/Czesio.blend) or [reuse the crane in the lab twin](lab/README.md). |
| Find the model for a RoboParty SolidWorks file | The [filename cross-reference](cad/solidworks-index.csv) gives the local part number. |
| Change a part | [Choose the right model](cad/migration.md#choosing-a-model), then follow [Adapting a part](cad/migration.md#adapting-a-part). |
| Design a mount for a purchased component | The [mounting references](cad/components/README.md) describe the origin, hole patterns and limits of each model. |
| Read or update the drawing of a CNC part | The [catalog](cad/README.md) links each drawing next to its part. [CNC drawings](cad/drawings/README.md) says what follows the model and what to check after a change. |
| Order a CNC part made to the RoboParty design | Use the [catalog](cad/README.md) for revisions and quantities per robot. The [CNC production package](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/02_Manufacturing/CNC_Machining) specifies threads, tolerances, material and finish. |
| See how parts fit together | Open the [assemblies](cad/assemblies/README.md) of the robot and its subassemblies. For the assembly steps, read the RoboParty [assembly manual](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/00_Docs/安装手册_0428.pdf) (PDF, in Chinese). |
| Set up a Damiao motor on the bench | Follow the [Damiao motor setup guide](docs/damiao-motor-setup/README.md). |

The [hardware notice](cad/NOTICE.md) gives the RoboParty revision and the
licence of the models.
