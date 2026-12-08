# Czesio mechanical design

Czesio is a humanoid robot based on the RoboParty ROBOTO_ORIGIN V2.0. This
repository holds its mechanical design in FreeCAD. It includes the chest and
arm assemblies, the populated RBE board, a positioning layout, individual
parts and calibration fixtures.

Use RoboParty's drawings for threads and tolerances, its bills of materials
for quantities and its assembly manual for the installation sequence.

## Getting started

Install Git LFS and FreeCAD. The library is tested with FreeCAD 1.1.4. Then
download the model files from the root of your clone:

```sh
git lfs install --local
git lfs pull
```

Open a model from the [parts catalog](cad/README.md) or the
[assembly index](cad/assemblies/README.md) in FreeCAD. Open assemblies from
inside your clone so FreeCAD can find the parts they reference.

## Common tasks

| Task | Where to look |
| --- | --- |
| Find the model for a RoboParty SolidWorks file | The [filename cross-reference](cad/solidworks-index.csv) gives the local part number. |
| Change a part | [Choose the right model](cad/migration.md#choosing-a-model), then follow [Adapting a part](cad/migration.md#adapting-a-part). |
| Design a mount for a purchased component | The [mounting references](cad/components/README.md) describe the origin, hole patterns and limits of each model. |
| Order a CNC part made to the RoboParty design | Use the drawing and bill of materials in the [CNC production package](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/02_Manufacturing/CNC_Machining). Our part numbers are the drawing numbers. |
| See how the original robot is assembled | Read the RoboParty [assembly manual](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/00_Docs/安装手册_0428.pdf) (PDF, in Chinese). |
| Set up a Damiao motor on the bench | Follow the [Damiao motor setup guide](docs/damiao-motor-setup/README.md). |

The [hardware notice](cad/NOTICE.md) gives the RoboParty revision and the
licence of the models.
