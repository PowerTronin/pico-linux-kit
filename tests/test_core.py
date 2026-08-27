import unittest

from pico_linux_kit.core import _log_signals, _verification


class CoreSignalTests(unittest.TestCase):
    def test_log_signals_detects_pico_openxr_runtime(self) -> None:
        text = """
I godot   : Created instance for OpenXR
I godot   : OpenGL API 3.3
I godot   : Controller input: profile changed hand=left role=/interaction_profiles/bytedance/pico4s_controller
I godot   : Controller status: L tracker=left_hand visible=true active=true
I PxrMetric: FPS=90/90,Pkg=org.androeed.picocadviewer,FrmId=42
"""

        signals = _log_signals(text, package_name="org.androeed.picocadviewer")

        self.assertTrue(signals["openxr_instance_created"])
        self.assertTrue(signals["opengl_seen"])
        self.assertTrue(signals["controller_status_seen"])
        self.assertTrue(signals["controller_input_seen"])
        self.assertTrue(signals["pico4s_controller_seen"])
        self.assertTrue(signals["fps_90_seen"])

    def test_log_signals_ignores_unrelated_fps_packages(self) -> None:
        text = """
I PxrMetric: FPS=90/90,Pkg=com.other.app,FrmId=7
I PxrMetric: FPS=45/90,Pkg=org.androeed.picocadviewer,FrmId=8
"""

        signals = _log_signals(text, package_name="org.androeed.picocadviewer")

        self.assertTrue(signals["fps_seen"])
        self.assertFalse(signals["fps_90_seen"])

    def test_log_signals_does_not_treat_androidruntime_plugin_as_crash(self) -> None:
        text = "I GodotPluginRegistry: Registering runtime plugin AndroidRuntime"

        signals = _log_signals(text)

        self.assertFalse(signals["fatal_seen"])

    def test_verification_fails_on_godot_errors(self) -> None:
        signals = {
            "godot_seen": True,
            "openxr_seen": True,
            "fps_seen": True,
            "fps_90_seen": True,
            "controller_status_seen": True,
            "fatal_seen": False,
            "godot_error_seen": True,
        }

        verification = _verification(signals, profile=None)

        self.assertFalse(verification["checks"]["no_godot_errors"])
        self.assertFalse(verification["passed"])


if __name__ == "__main__":
    unittest.main()
