import random
import time

class IMUSimulator:
    """IMU传感器模拟器（真实环境替换为硬件驱动）"""
    def __init__(self):
        self.last_fall_time = 0
        self.fall_probability = 0.01  # 每100次检测触发1次跌倒（测试用）
    
    def check_fall(self) -> bool:
        """模拟跌倒检测算法"""
        # 真实实现应分析加速度+角速度突变
        if time.time() - self.last_fall_time > 10:  # 10秒冷却
            if random.random() < self.fall_probability:
                self.last_fall_time = time.time()
                print("\n[⚠️] IMU: 检测到加速度突变 (ax=8.2m/s², ay=-3.1m/s², az=1.8m/s²)")
                return True
        return False
    
    def force_fall(self):
        """强制触发跌倒（用于测试）"""
        print("\n[⚠️] IMU: 强制触发跌倒事件")
        self.last_fall_time = time.time()
        self.check_fall()  # 触发主流程