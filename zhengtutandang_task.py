"""异环「征途坦荡」限时活动一轮：F4 手机菜单进入活动，匹配坦克对局，空炮刷积分。

同时支持 ok-script MCP run_task 与 ok-nte GUI 任务卡。
GUI 任务卡名称：【限时任务】征途坦荡·空炮积分，活动过期后请从 GUI 下架并归档。
"""

import json
from datetime import datetime, timezone

from ok import BaseTask
from ok.feature.Box import Box
from ok.util.config import Config
from src.tasks.NTEOneTimeTask import NTEOneTimeTask


class ZhengTuTanDangTask(NTEOneTimeTask, BaseTask):
    """Run one full 征途坦荡 match and record every observable step."""

    TASK_NAME = "【限时任务】征途坦荡·空炮积分"
    DESCRIPTION = (
        "限时活动：F4 手机菜单→活动→征途坦荡→开始匹配；进入坦克对局后按住右键瞄准，"
        "连续左键空炮直到对局结束。活动过期后请下架本任务卡并归档。"
    )

    CONF_RUN_MODE = "运行模式"
    CONF_LOOP_COUNT = "循环次数"
    CONF_INTERMISSION = "轮次间等待(秒)"
    RUN_SINGLE = "单轮"
    RUN_COUNT = "指定次数"
    RUN_FOREVER = "一直跑"

    FIRE_INTERVAL = 0.09
    CHECK_EVERY = 100  # about 15-20 seconds
    MAX_MATCH_SECONDS = 560
    MAX_SETUP_SECONDS = 90

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = self.TASK_NAME
        self.description = self.DESCRIPTION
        self.actions = []
        self._setup_config()

    def set_check_monthly_card(self, next_day=False):
        """NTEOneTimeTask expects this BaseNTETask hook; this task ignores it."""
        self.next_monthly_card_start = None

    # ------------------------------------------------------------------ config
    def load_config(self):
        """Use a stable config name so updates never collide with other cards."""
        self.config = Config(
            "ZhengTuTanDangTask", self.default_config, validator=self.validate
        )

    def _setup_config(self):
        self.default_config.update(
            {
                self.CONF_RUN_MODE: self.RUN_SINGLE,
                self.CONF_LOOP_COUNT: 3,
                self.CONF_INTERMISSION: 5,
            }
        )
        self.config_type[self.CONF_RUN_MODE] = {
            "type": "drop_down",
            "options": [self.RUN_SINGLE, self.RUN_COUNT, self.RUN_FOREVER],
            "sub_configs": {
                self.RUN_SINGLE: [],
                self.RUN_COUNT: [self.CONF_LOOP_COUNT],
                self.RUN_FOREVER: [],
            },
        }
        self.config_type[self.CONF_LOOP_COUNT] = {"min": 1, "max": 50}
        self.config_type[self.CONF_INTERMISSION] = {"min": 0, "max": 120}
        self.config_description.update(
            {
                self.CONF_RUN_MODE: "单轮=跑一次；指定次数=按下方次数循环；一直跑=持续循环直到手动停止任务",
                self.CONF_LOOP_COUNT: "仅「指定次数」模式生效，1-50 轮",
                self.CONF_INTERMISSION: "两轮之间等待秒数，给游戏回到大世界和匹配冷却留时间",
            }
        )

    def _run_plan(self):
        mode = str(self.config.get(self.CONF_RUN_MODE, self.RUN_SINGLE) or self.RUN_SINGLE)
        if mode == self.RUN_FOREVER:
            return None
        if mode == self.RUN_COUNT:
            try:
                return max(1, int(self.config.get(self.CONF_LOOP_COUNT, 3) or 3))
            except (TypeError, ValueError):
                return 3
        return 1

    def _intermission(self):
        try:
            return max(0, int(self.config.get(self.CONF_INTERMISSION, 5) or 5))
        except (TypeError, ValueError):
            return 5

    # ------------------------------------------------------------------ helpers
    def _now(self):
        return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")

    def _record(self, action, detail=None, level="info"):
        entry = {"time": self._now(), "action": action, "detail": detail or {}}
        self.actions.append(entry)
        message = f"zt: {action}"
        if detail:
            message += " " + json.dumps(detail, ensure_ascii=False)
        if level == "warning":
            self.log_warning(message)
        else:
            self.log_info(message)
        self._flush_log()

    def _flush_log(self):
        try:
            path = self.artifact_directory / "actions.json"
            path.write_text(
                json.dumps(self.actions, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except Exception as exc:  # diagnostics must not break automation
            self.log_warning(f"zt: failed to write action log: {exc}")

    def _capture(self, name):
        self.screenshot(name)
        self._record("screenshot", {"name": name})

    def _ocr_first(self, patterns, region=(0.0, 0.0, 1.0, 1.0)):
        boxes = self.ocr(*region, match=patterns)
        return boxes[0] if boxes else None

    def _click_box(self, box, name):
        cx, cy = box.center()
        self.click(cx, cy, name=name, after_sleep=0.4)
        self._record("click", {"name": name, "x": cx, "y": cy, "text": box.name})

    def _send(self, key, name, after_sleep=0.5):
        self.send_key(key, after_sleep=after_sleep)
        self._record("key", {"name": name, "key": key, "after_sleep": after_sleep})

    def _scroll(self, count, name):
        self.scroll_relative(0.09, 0.52, count)
        self.sleep(0.8)
        self.next_frame()
        self._record("scroll", {"name": name, "count": count})

    # ------------------------------------------------------------ task contract
    def reset_to_start(self):
        self._record("reset", {"note": "close stray overlays before opening the guide"})
        self.send_key("esc", after_sleep=0.8)

    def verify_start_state(self):
        frame = self.executor.next_frame(time_out=5)
        assert frame is not None and frame.size > 0, "Target UI is unavailable"
        self._capture("zt_start")
        self._record("verify_start", {"frame": frame.size})

    def run(self):
        # NTEOneTimeTask prepares capture/interaction for GUI task cards.
        super().run()
        plan = self._run_plan()
        completed = 0
        while plan is None or completed < plan:
            # Close any leftover activity/phone overlay before starting a round.
            self.send_key("esc", after_sleep=0.6)
            self._record(
                "round_start",
                {"round": completed + 1, "plan": "forever" if plan is None else plan},
            )
            self._open_activity()
            self._start_match()
            self._play_match()
            self._capture("zt_after_match")
            completed += 1
            self._record("round_done", {"completed": completed})
            if plan is not None and completed >= plan:
                break
            wait = self._intermission()
            if wait:
                self.sleep(wait)
        self._record("done", {"completed": completed, "plan": "forever" if plan is None else plan})
        return True

    # ------------------------------------------------------------------- stages
    def _phone_activity_icon(self):
        icon = self._ocr_first(
            ["活动", "活動"],
            (0.70, 0.25, 1.0, 0.65),
        )
        if icon:
            return icon
        # OCR sometimes misses the tiny tile label at native resolution.
        # This is the 活动 tile centre on the 2560x1440 phone overlay.
        return Box(2030, 590, 90, 80, name="活动(fixed)")

    def _open_activity(self):
        # User correction: F4 opens the phone overlay directly; the 活动 tile
        # then opens the activity list. F1 is not needed for this route.
        self._send("f4", "open phone menu", 2.0)
        self._capture("zt_phone")
        phone = self._phone_activity_icon()
        self._click_box(phone, "phone activity tile")
        self._capture("zt_activity_top")

        target = None
        for attempt in range(6):
            target = self._ocr_first(
                ["征途坦荡", "征途坦蕩"],
                (0.01, 0.15, 0.18, 0.92),
            )
            if target:
                self._record("found_event", {"attempt": attempt, "text": target.name})
                break
            self._scroll(-3, f"find event scroll {attempt + 1}")
        if not target:
            raise AssertionError("活动列表中未找到「征途坦荡」")
        self._click_box(target, "征途坦荡")
        self._capture("zt_event_detail")

    def _start_match(self):
        button = None
        for attempt in range(6):
            button = self._ocr_first(
                ["开始匹配", "開始匹配"],
                (0.70, 0.84, 1.0, 1.0),
            )
            if button:
                break
            self.sleep(0.6)
            self.next_frame()
        if not button:
            raise AssertionError("开始匹配 button not found on 征途坦荡 detail page")
        self._click_box(button, "开始匹配")

        # Loading screen and server matchmaking.
        self._capture("zt_matchmaking")
        ready = False
        for attempt in range(self.MAX_SETUP_SECONDS // 2):
            self.sleep(2)
            self.next_frame()
            hint = self._ocr_first(
                ["刹车", "SPACE", "坦途核心"],
                (0.70, 0.0, 1.0, 0.85),
            )
            if hint:
                ready = True
                self._record("match_ready", {"attempt": attempt, "hint": hint.name})
                break
        if not ready:
            raise AssertionError("坦克对局没有在预期时间内开始")
        self._capture("zt_match_start")
        self._record("match_started", {"note": "right mouse aim + repeated left mouse fire"})

    def _play_match(self):
        shots = 0
        missed_hint_streak = 0
        cycles = int(self.MAX_MATCH_SECONDS / self.FIRE_INTERVAL)
        self.mouse_down(1280, 620, name="hold aim", key="right")
        self._record("aim_down", {"x": 1280, "y": 620, "button": "right"})
        try:
            for i in range(cycles):
                self.mouse_down(name=f"fire {shots}", key="left")
                self.sleep(self.FIRE_INTERVAL)
                self.mouse_up(name=f"fire {shots}", key="left")
                shots += 1

                if shots % self.CHECK_EVERY == 0:
                    frame = self.executor.next_frame(time_out=5)
                    end = self._ocr_first(
                        ["结算", "结算奖励", "返回", "领取奖励", "胜利", "失败"],
                        (0.0, 0.0, 1.0, 1.0),
                    )
                    hint = self._ocr_first(
                        ["刹车", "SPACE"],
                        (0.82, 0.30, 1.0, 0.75),
                    )
                    status = {
                        "shots": shots,
                        "frame": frame.size if frame is not None else None,
                        "end_hint": end.name if end else None,
                        "match_hint": hint.name if hint else None,
                    }
                    self._record("fire_progress", status)
                    if end:
                        self._record("match_ended", {"by": "settlement OCR", "shots": shots})
                        break
                    if hint:
                        missed_hint_streak = 0
                    else:
                        missed_hint_streak += 1
                        if missed_hint_streak >= 3:
                            self._record(
                                "match_ended",
                                {"by": "control hints disappeared", "shots": shots},
                                level="warning",
                            )
                            break
                else:
                    self.sleep(0.02)
        finally:
            self.mouse_up(name="release aim", key="right")
            self._record("aim_up", {"button": "right", "total_shots": shots})

        self._capture("zt_fire_finished")
        self._record("fire_finished", {"total_shots": shots})


def __getattr__(name):
    """Expose the GUI class as Task for the MCP run_task loader only."""
    if name == "Task":
        return ZhengTuTanDangTask
    raise AttributeError(name)
