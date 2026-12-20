"""Offline RPO policy sensitivity to the CAD payload. No hardware interface."""

import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco as mj
import numpy as np
import onnxruntime as ort
import yaml

HERE = Path(__file__).resolve().parent


def scene(path, mode, head_dir=None):
    root = ET.parse(path).getroot()
    compiler = root.find("compiler")
    compiler.set("meshdir", str((path.parent / compiler.get("meshdir")).resolve()))
    torso = root.find(".//body[@name='torso_link']")
    # Transfer the 29.5 mm shoulder-to-bridge offset to the RPO left shoulder.
    top = (
        float(torso.find("body[@name='left_arm_pitch_link']").get("pos").split()[2])
        + 0.0295
    )
    if head_dir and mode in ("locked", "moving"):
        body = ET.parse(head_dir / f"{mode}.xml").getroot()
        body.set("pos", f"0 0 {top}")
        torso.append(body)
    elif mode == "locked":
        inertial = ET.parse(HERE / "head-locked.urdf").find(".//inertial")
        body = ET.SubElement(torso, "body", name="neck_base", pos=f"0 0 {top}")
        tensor = inertial.find("inertia")
        ET.SubElement(
            body,
            "inertial",
            mass=inertial.find("mass").get("value"),
            pos=inertial.find("origin").get("xyz"),
            fullinertia=" ".join(
                tensor.get("i" + k) for k in ("xx", "yy", "zz", "xy", "xz", "yz")
            ),
        )
    elif mode == "moving":
        body = ET.parse(HERE / "head-inertia.xml").getroot()
        body.set("pos", f"0 0 {top}")
        torso.append(body)
    model = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    np.testing.assert_array_equal(model.actuator_trnid[:, 0], np.arange(1, 24))
    assert model.nq == 30 + 3 * (mode == "moving")
    return model


def start(model, default):
    data = mj.MjData(model)
    data.qpos[7:30] = default
    mj.mj_forward(model, data)

    def bottom(name):
        geom = np.flatnonzero(model.geom_bodyid == model.body(name).id)[0]
        mesh = model.geom_dataid[geom]
        assert mesh >= 0
        start = model.mesh_vertadr[mesh]
        verts = model.mesh_vert[start : start + model.mesh_vertnum[mesh]]
        return (verts @ data.geom_xmat[geom].reshape(3, 3)[2]).min() + data.geom_xpos[
            geom, 2
        ]

    data.qpos[2] += 0.0001 - min(
        bottom(side + "_ankle_roll_link") for side in ("left", "right")
    )
    mj.mj_forward(model, data)
    # Whole-body inertia about the transverse axis through the two ankles.
    origin = (
        sum(data.body(side + "_ankle_roll_link").xpos for side in ("left", "right")) / 2
    )
    radius2 = np.sum((data.xipos - origin)[:, [0, 2]] ** 2, axis=1)
    inertia = model.body_mass @ radius2 + np.sum(
        model.body_inertia * data.ximat.reshape(-1, 3, 3)[:, 1, :] ** 2
    )
    return data, np.array([model.body_mass.sum(), *data.subtree_com[0], inertia])


def trial(model, mode, speed, policy, cfg):
    q0, kp, kd, order = (
        np.asarray(cfg[k]) for k in ("joint_default_angle", "kp", "kd", "usd2urdf")
    )
    data, initial = start(model, q0)
    print(mode, "mass, COM, ankle Iyy", initial.round(6), flush=True)
    history = np.zeros((10, 78), dtype=np.float32)
    previous = np.zeros(23)
    target = q0.copy()
    dt = model.opt.timestep
    step = round(cfg["dt"] / dt)
    assert np.isclose(step * dt, cfg["dt"])
    peak = 0.0
    motion = np.zeros(3)
    if mode == "moving":
        # R4 and R5 put yaw last. Keep gains and targets in optical axis order.
        joint_ids = [
            model.joint("neck_" + name).id for name in ("yaw", "pitch", "roll")
        ]
        positions = model.jnt_qposadr[joint_ids]
        dofs = model.jnt_dofadr[joint_ids]
        np.testing.assert_array_equal(np.sort(dofs), np.arange(29, 32))
    result = "completed"
    for i in range(round(10 / dt)):
        t = i * dt
        if i % step == 0:
            down = -data.xmat[1].reshape(3, 3)[2]
            peak = max(peak, np.degrees(np.arccos(np.clip(-down[2], -1, 1))))
            if down[2] > cfg["gravity_z_upper"] or not np.isfinite(data.qpos).all():
                result = "aborted"
                break
            angles, velocity = data.qpos[7:30], data.qvel[6:29]
            if i % (step * cfg["decimation"]) == 0:
                command = [speed if t >= 2 else 0.0, 0.0, 0.0]
                obs = np.concatenate(
                    (
                        data.qvel[3:6],
                        down,
                        command,
                        (angles - q0)[order],
                        velocity[order],
                        previous,
                    )
                )
                history[:-1] = history[1:]
                history[-1] = obs
                if i == 0:
                    history[:] = obs
                previous = policy.run(
                    None, {policy.get_inputs()[0].name: history.reshape(1, -1)}
                )[0].reshape(23)
                target[order] = q0[order] + cfg["action_scale"][0] * previous
            data.ctrl[:] = kp * (target - angles) - kd * velocity
        if mode == "moving":
            # Small independent scan on ideal joint axes, with smooth onset.
            u = max(t - 2, 0.0)
            goal = (
                np.radians([10, 5, 3]) * np.sin([2 * u, 2.4 * u, 1.5 * u]) * min(u, 1)
            )
            effort = (
                data.qfrc_bias[dofs]
                + [3, 2, 2] * (goal - data.qpos[positions])
                - [0.22, 0.14, 0.16] * data.qvel[dofs]
            )
            data.qfrc_applied[dofs] = np.clip(effort, -0.4, 0.4)
            motion = np.maximum(motion, abs(data.qpos[positions]))
        mj.mj_step(model, data)
    print(
        f"{mode} {speed:.2f} {result} {data.time:.3f}s xyz {data.qpos[:3].round(3)} max tilt {peak:.2f} deg scan {np.degrees(motion).round(2)}",
        flush=True,
    )
    return initial, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, required=True)
    parser.add_argument("--policy-dir", type=Path, required=True)
    parser.add_argument(
        "--head-dir",
        type=Path,
        help="Override R3 with locked.xml and moving.xml payloads",
    )
    args = parser.parse_args()
    cfg = yaml.safe_load((args.policy_dir / "configs/default.yaml").read_text())[
        "inference_node"
    ]["ros__parameters"]
    if (
        cfg["frame_stacks"] != [10]
        or cfg["obs_stack_orders"] != ["frame_major"]
        or cfg["joint_num"] != 23
        or cfg["action_scale"] != [0.25]
        or cfg["act_alpha"] != 1
        or any(v != 1 for k, v in cfg.items() if k.startswith("obs_scales_"))
    ):
        raise ValueError("This runner expects the 23-joint RPO frame-major profile")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    policy = ort.InferenceSession(
        str(args.policy_dir / "models" / cfg["model_names"][0]),
        opts,
        providers=["CPUExecutionProvider"],
    )
    states = {}
    failed = []
    for mode in ("stock", "locked", "moving"):
        model = scene(args.scene, mode, args.head_dir)
        for speed in [0.0, 0.3]:
            states[mode], state = trial(model, mode, speed, policy, cfg)
            if state != "completed":
                failed.append((mode, speed))
    np.testing.assert_allclose(states["locked"], states["moving"], atol=1e-6)
    if failed:
        raise SystemExit(f"Gravity cutoff or invalid state in {failed}")


if __name__ == "__main__":
    main()
