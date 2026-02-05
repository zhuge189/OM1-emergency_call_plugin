# OM1-emergency_call_plugin
可运行的应急呼叫插件
基于 OpenMind/OM1（全球首个开源AI原生机器人操作系统，硬件无关、模块化架构）,适配 OM1 的 Perception → Memory → Planning → Action 四层架构,支持 Docker 一键部署，包含模拟测试环境，可直接运行验证。
✅ 插件特性
 🚨 多模态触发：语音关键词 + 跌倒检测（IMU）+ 物理按钮
 📱 三级响应：家属通知 → 电话呼叫 → 急救中心联动
 🔒 隐私保护：端到端加密 + 72小时自动删除
 🧪 内置模拟器：无真实机器人也可测试全流程
 🐳 Docker 封装：5分钟快速部署

📦 完整代码结构
emergency_call_plugin/
├── Dockerfile                     # 一键部署镜像
├── requirements.txt               # 依赖清单
├── config.yaml                    # 用户配置文件
├── plugin.py                      # 插件主逻辑（OM1 Module API）
├── sensors/
│   ├── imu_simulator.py           # IMU跌倒模拟器
│   └── voice_trigger.py           # 语音关键词检测
├── comms/
│   ├── notifier.py                # 通知推送（短信/邮件）
│    └── emergency_caller.py        # 电话呼叫（Twilio模拟）
├── utils/
│   ├── location.py                # 位置服务（GPS+SLAM融合）
│   └── privacy_guard.py           # 隐私保护模块
└── test/
    └── test_emergency_flow.py     # 端到端测试脚本
    
🚀 快速启动指南

方式1：本地直接运行（推荐测试）

bash:
# 1. 克隆插件仓库
git clone https://github.com/zhuge189/OM1-emergency_call_plugin

cd emergency_call_plugin

# 2. 安装依赖
pip install -r requirements.txt

# 3. 修改 config.yaml 中的联系人信息

# 4. 运行插件
python plugin.py

# 5. 在终端输入 TRIGGER_FALL 模拟跌倒事件

方式2：Docker 一键部署

bash:
# 构建镜像
docker build -t om1-emergency-plugin .

# 运行容器（挂载配置文件）
docker run -it --rm \

  -v $(pwd)/config.yaml:/app/config.yaml \
 
  om1-emergency-plugin

方式3：集成到 OM1 主系统

python:

# 在OM1主程序中加载插件

from emergency_call_plugin.plugin import create_module

emergency_plugin = create_module("/path/to/config.yaml")

om1_runtime.register_module("emergency_call", emergency_plugin)

emergency_plugin.start()
