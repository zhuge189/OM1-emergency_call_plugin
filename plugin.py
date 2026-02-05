#!/usr/bin/env python3
"""
OM1 Emergency Call Plugin
符合 OM1 Module API 规范：https://github.com/OpenMind/OM1/blob/main/docs/module_api.md
"""
import os
import time
import yaml
import json
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sensors.imu_simulator import IMUSimulator
from sensors.voice_trigger import VoiceTrigger
from comms.notifier import Notifier
from comms.emergency_caller import EmergencyCaller
from utils.location import LocationService
from utils.privacy_guard import PrivacyGuard

class EmergencyCallPlugin:
    def __init__(self, config_path: str = "config.yaml"):
        # 加载配置
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        # 初始化子模块
        self.imu = IMUSimulator() if self.config.get('simulation_mode') else None
        self.voice = VoiceTrigger(keywords=["救命", "help", "摔倒", "fall"])
        self.notifier = Notifier(self.config['emergency_contacts'])
        self.caller = EmergencyCaller(self.config['emergency_contacts'])
        self.location = LocationService()
        self.privacy = PrivacyGuard(retention_hours=self.config['privacy']['video_retention_hours'])
        
        # 状态管理
        self.is_active = False
        self.current_emergency_id = None
        self.emergency_start_time = None
        self.cancel_requested = False
        
        print(f"[✅] EmergencyCallPlugin v1.0 已加载 (模拟模式: {self.config.get('simulation_mode', False)})")

    def start(self):
        """启动插件监听"""
        self.is_active = True
        print("[📡] 应急呼叫插件已启动，监听中...")
        
        # 启动多线程监听
        threading.Thread(target=self._listen_imu, daemon=True).start()
        threading.Thread(target=self._listen_voice, daemon=True).start()
        print("[💡] 测试提示：在终端输入 'TRIGGER_FALL' 模拟跌倒事件")

    def _listen_imu(self):
        """IMU跌倒检测监听"""
        while self.is_active:
            if self.imu and self.imu.check_fall():
                self._trigger_emergency("fall_detection", "检测到用户跌倒")
            time.sleep(0.1)

    def _listen_voice(self):
        """语音关键词监听"""
        while self.is_active:
            keyword = self.voice.listen_once(timeout=0.5)
            if keyword:
                self._trigger_emergency("voice_trigger", f"语音触发: '{keyword}'")
            time.sleep(0.1)

    def _trigger_emergency(self, trigger_type: str, description: str):
        """触发应急流程"""
        if self.cancel_requested:
            print("[⏸️] 取消请求中，跳过本次触发")
            return
            
        self.current_emergency_id = f"EMG-{int(time.time())}"
        self.emergency_start_time = datetime.now()
        self.cancel_requested = False
        
        print(f"\n[🚨] EMERGENCY TRIGGERED (ID: {self.current_emergency_id})")
        print(f"    触发类型: {trigger_type}")
        print(f"    描述: {description}")
        print(f"    位置: {self.location.get_current_location()}")
        
        # 启动15秒取消倒计时（用户可语音取消）
        cancel_thread = threading.Thread(
            target=self._countdown_and_respond,
            args=(15, trigger_type, description),
            daemon=True
        )
        cancel_thread.start()

    def _countdown_and_respond(self, countdown_sec: int, trigger_type: str, description: str):
        """倒计时并分级响应"""
        for sec in range(countdown_sec, 0, -1):
            if self.cancel_requested:
                print(f"[✅] 用户在 {countdown_sec-sec+1}s 内取消求助")
                self._cancel_emergency()
                return
            print(f"    倒计时: {sec}s (说'取消'可中止)", end='\r')
            time.sleep(1)
        
        # 倒计时结束，执行分级响应
        self._execute_response(trigger_type, description)

    def _execute_response(self, trigger_type: str, description: str):
        """执行三级应急响应"""
        # === Level 1: 通知家属 ===
        print("\n[📤] Level 1: 推送通知至家属App...")
        location = self.location.get_current_location()
        message = (
            f"⚠️ 紧急求助 (ID: {self.current_emergency_id})\n"
            f"📍 位置: {location}\n"
            f"⏰ 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"🚨 原因: {description}"
        )
        self.notifier.send_push(message)
        self.notifier.send_sms(message)
        
        # === Level 2: 电话呼叫 ===
        print("[📞] Level 2: 拨打紧急联系人电话...")
        call_result = self.caller.make_call(
            contact_index=0,
            message=f"机器人检测到紧急情况，请立即查看App通知并回应"
        )
        
        if not call_result['answered']:
            print("[🔥] Level 3: 联系人未接听，升级至急救中心...")
            # 此处应对接120/119 API（测试模式仅打印）
            print(f"    [SIM] 模拟拨打120: 患者位于 {location}，疑似跌倒")
            print(f"    [SIM] 已发送结构化数据: {{'age': 78, 'condition': 'fall', 'location': '{location}'}}")
        
        # 启动视频录制（隐私保护模式）
        print("[📹] 启动现场视频录制（加密存储，72小时后自动删除）")
        video_path = self.privacy.start_recording(self.current_emergency_id)
        print(f"    视频保存至: {video_path}")

    def _cancel_emergency(self):
        """取消当前应急流程"""
        self.cancel_requested = True
        self.current_emergency_id = None
        self.privacy.stop_recording()
        print("[✅] 应急流程已取消，视频已删除")

    def cancel_via_voice(self):
        """语音取消接口（供OM1语音模块调用）"""
        if self.current_emergency_id:
            self.cancel_requested = True
            print("[🗣️] 语音指令'取消'已接收")

    def get_status(self) -> Dict:
        """返回插件状态（供OM1 Dashboard调用）"""
        return {
            "plugin_name": "emergency_call",
            "version": "1.0",
            "is_active": self.is_active,
            "current_emergency_id": self.current_emergency_id,
            "uptime_seconds": int(time.time() - self.emergency_start_time.timestamp()) 
                if self.emergency_start_time else 0,
            "simulation_mode": self.config.get('simulation_mode', False)
        }

# =============== OM1 Module Entry Point ===============
def create_module(config_path: str = "config.yaml"):
    """OM1 标准模块工厂函数"""
    return EmergencyCallPlugin(config_path)

if __name__ == "__main__":
    # 本地测试模式
    plugin = create_module()
    plugin.start()
    
    # 模拟控制台交互
    while True:
        cmd = input("\n[⌨️] 输入命令 (TRIGGER_FALL / CANCEL / STATUS / QUIT): ").strip().upper()
        if cmd == "TRIGGER_FALL":
            if plugin.imu:
                plugin.imu.force_fall()
        elif cmd == "CANCEL":
            plugin.cancel_via_voice()
        elif cmd == "STATUS":
            print(json.dumps(plugin.get_status(), indent=2, ensure_ascii=False))
        elif cmd == "QUIT":
            print("退出插件...")
            break