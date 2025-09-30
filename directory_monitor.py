"""
目录文件监控模块
负责监控指定目录中acct_*.pkl文件的变化
"""

import os
import time
import subprocess
import sys
import logging
import json
from typing import Set

class DirectoryMonitor:
    def __init__(self, monitor_directory: str, state_file: str = None, auto_save_state: bool = True):
        """
        初始化目录监控器
        
        Args:
            monitor_directory: 要监控的目录路径
            state_file: 状态文件路径，用于保持监控状态
            auto_save_state: 是否自动保存状态（用于file_monitor.py集成）
        """
        self.monitor_directory = monitor_directory
        self.state_file = state_file or f".{os.path.basename(monitor_directory.rstrip('/'))}_monitor_state.json"
        self.file_timestamps = {}  # 存储文件的最后修改时间
        self.auto_save_state = auto_save_state
        self.logger = logging.getLogger(__name__)
        self._load_state()
        self._initialize_directory_state()
    
    def _load_state(self):
        """从状态文件加载监控状态"""
        try:
            if os.path.exists(self.state_file):
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    state = json.load(f)
                    self.file_timestamps = state.get('file_timestamps', {})
                    self.logger.debug(f"从状态文件加载监控状态: {self.state_file}")
            else:
                self.logger.debug("状态文件不存在，使用空状态")
        except Exception as e:
            self.logger.warning(f"加载状态文件失败: {e}")
            self.file_timestamps = {}
    
    def _save_state(self):
        """保存监控状态到文件"""
        if not self.auto_save_state:
            return
            
        try:
            state = {
                'file_timestamps': self.file_timestamps,
                'last_update': time.time()
            }
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
            self.logger.debug(f"保存监控状态到文件: {self.state_file}")
        except Exception as e:
            self.logger.warning(f"保存状态文件失败: {e}")
    
    def _initialize_directory_state(self):
        """初始化目录状态"""
        try:
            if os.path.exists(self.monitor_directory):
                # 只有在没有状态文件时才扫描目录
                if not os.path.exists(self.state_file):
                    self._scan_directory()
                self.logger.info(f"目录监控初始化完成: {self.monitor_directory}")
            else:
                self.logger.warning(f"监控目录不存在: {self.monitor_directory}")
                # 创建目录
                os.makedirs(self.monitor_directory, exist_ok=True)
                self.logger.info(f"已创建监控目录: {self.monitor_directory}")
        except Exception as e:
            self.logger.error(f"初始化目录状态失败: {e}")
    
    def _scan_directory(self):
        """扫描目录，记录所有acct_*.pkl文件的状态"""
        try:
            self.file_timestamps.clear()
            
            for filename in os.listdir(self.monitor_directory):
                if self._is_target_file(filename):
                    file_path = os.path.join(self.monitor_directory, filename)
                    if os.path.isfile(file_path):
                        mtime = os.path.getmtime(file_path)
                        self.file_timestamps[filename] = mtime
            
            self.logger.debug(f"扫描到{len(self.file_timestamps)}个目标文件")
            
        except Exception as e:
            self.logger.error(f"扫描目录失败: {e}")
    
    def _is_target_file(self, filename: str) -> bool:
        """
        判断是否为监控目标文件
        
        Args:
            filename: 文件名
            
        Returns:
            是否为acct_*.pkl格式的文件
        """
        return filename.startswith('acct_') and filename.endswith('.pkl')
    
    def _extract_acct_code(self, filename: str) -> str:
        """
        从文件名中提取acct_code
        
        Args:
            filename: 文件名，格式为acct_{acct_code}.pkl
            
        Returns:
            提取的acct_code
        """
        try:
            # 移除前缀'acct_'和后缀'.pkl'
            acct_code = filename[5:-4]  # 去掉'acct_'和'.pkl'
            return acct_code
        except Exception as e:
            self.logger.error(f"提取acct_code失败，文件名: {filename}, 错误: {e}")
            return ""
    
    def check_changes(self) -> Set[str]:
        """
        检查目录文件变化并处理变化的acct_code
        
        Returns:
            发生变化的acct_code集合
        """
        changed_acct_codes = set()
        
        try:
            if not os.path.exists(self.monitor_directory):
                self.logger.warning(f"监控目录不存在: {self.monitor_directory}")
                return changed_acct_codes
            
            # 获取当前目录中的所有文件
            current_files = set()
            current_timestamps = {}
            
            for filename in os.listdir(self.monitor_directory):
                if self._is_target_file(filename):
                    file_path = os.path.join(self.monitor_directory, filename)
                    if os.path.isfile(file_path):
                        current_files.add(filename)
                        current_timestamps[filename] = os.path.getmtime(file_path)
            
            # 检查新增的文件
            new_files = current_files - set(self.file_timestamps.keys())
            for filename in new_files:
                acct_code = self._extract_acct_code(filename)
                if acct_code:
                    changed_acct_codes.add(acct_code)
                    self.logger.info(f"发现新增文件: {filename}, acct_code: {acct_code}")
            
            # 检查修改的文件
            for filename in current_files:
                if filename in self.file_timestamps:
                    old_mtime = self.file_timestamps[filename]
                    new_mtime = current_timestamps[filename]
                    
                    if new_mtime > old_mtime:
                        acct_code = self._extract_acct_code(filename)
                        if acct_code:
                            changed_acct_codes.add(acct_code)
                            self.logger.info(f"发现修改文件: {filename}, acct_code: {acct_code}")
            
            # 检查删除的文件
            deleted_files = set(self.file_timestamps.keys()) - current_files
            for filename in deleted_files:
                acct_code = self._extract_acct_code(filename)
                if acct_code:
                    self.logger.info(f"发现删除文件: {filename}, acct_code: {acct_code}")
                    # 删除文件不触发处理，只记录日志
            
            # 更新文件时间戳记录
            self.file_timestamps = current_timestamps.copy()
            # 保存状态到文件
            self._save_state()
            
            if changed_acct_codes:
                self.logger.info(f"检测到目录文件变化，影响的acct_code: {changed_acct_codes}")
                # 处理每个变化的acct_code
                self._process_changed_codes(changed_acct_codes)
            
        except Exception as e:
            self.logger.error(f"检查目录文件变化时发生错误: {e}")
        
        return changed_acct_codes
    
    def _process_changed_codes(self, acct_codes: Set[str]):
        """
        处理变化的acct_code
        
        Args:
            acct_codes: 发生变化的acct_code集合
        """
        for acct_code in acct_codes:
            try:
                self.logger.info(f"处理目录变化检测到的acct_code: {acct_code}")
                
                # 调用test.py脚本
                cmd = [sys.executable, '-m', 'test', '-a', acct_code]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                
                if result.returncode == 0:
                    self.logger.info(f"成功处理acct_code {acct_code}: {result.stdout.strip()}")
                else:
                    self.logger.error(f"处理acct_code {acct_code} 失败: {result.stderr.strip()}")
                    
            except subprocess.TimeoutExpired:
                self.logger.error(f"处理acct_code {acct_code} 超时")
            except Exception as e:
                self.logger.error(f"处理acct_code {acct_code} 时发生异常: {e}")


def _load_config(config_file: str) -> dict:
    """
    加载配置文件
    
    Args:
        config_file: 配置文件路径
        
    Returns:
        配置字典
    """
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        logging.info(f"配置文件加载成功: {config_file}")
        return config
    except FileNotFoundError:
        logging.error(f"配置文件不存在: {config_file}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        logging.error(f"配置文件格式错误: {e}")
        sys.exit(1)
    except Exception as e:
        logging.error(f"加载配置文件失败: {e}")
        sys.exit(1)


def _setup_logging(config: dict) -> logging.Logger:
    """
    设置日志记录
    
    Args:
        config: 配置字典
        
    Returns:
        logger
    """
    log_level = getattr(logging, config.get('log_level', 'INFO').upper())
    
    # 清除现有的handlers
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    
    # 设置新的handlers
    file_handler = logging.FileHandler('directory_monitor.log', encoding='utf-8')
    console_handler = logging.StreamHandler(sys.stdout)
    
    # 设置格式
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # 添加handlers
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    root_logger.setLevel(log_level)
    
    return logging.getLogger(__name__)


def main():
    """DirectoryMonitor 独立运行的主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='目录文件监控器 - 监控acct_*.pkl文件变化')
    parser.add_argument('--config', default='config.json', 
                       help='配置文件路径 (默认: config.json)')
    parser.add_argument('--once', action='store_true', 
                       help='只执行一次检查')
    
    args = parser.parse_args()
    
    # 加载配置
    config = _load_config(args.config)
    
    # 设置日志
    logger = _setup_logging(config)
    
    try:
        # 从配置中获取参数
        monitor_directory = config.get('monitor_directory', 'test/allocate/')
        check_interval = config.get('check_interval', 1)
        
        # 创建监控器
        logger.info(f"初始化目录监控器，监控目录: {monitor_directory}")
        monitor = DirectoryMonitor(monitor_directory)
        
        if args.once:
            # 单次检查模式
            logger.info("执行单次检查...")
            changed_codes = monitor.check_changes()
            
            if changed_codes:
                logger.info(f"检测到 {len(changed_codes)} 个acct_code变化: {changed_codes}")
                print(f"检测到变化的acct_code: {changed_codes}")
            else:
                logger.info("未检测到任何变化")
                print("未检测到任何变化")
        else:
            # 持续监控模式
            logger.info(f"开始持续监控，检查间隔: {check_interval}秒")
            print(f"开始持续监控目录: {monitor_directory}")
            print(f"检查间隔: {check_interval}秒")
            print("按 Ctrl+C 停止监控")
            
            try:
                while True:
                    changed_codes = monitor.check_changes()
                    
                    if changed_codes:
                        logger.info(f"检测到 {len(changed_codes)} 个acct_code变化: {changed_codes}")
                        print(f"[{time.strftime('%H:%M:%S')}] 检测到变化: {changed_codes}")
                    else:
                        logger.debug("未检测到任何变化")
                    
                    time.sleep(check_interval)
                    
            except KeyboardInterrupt:
                logger.info("收到中断信号，停止监控")
                print("\n监控已停止")
                
    except Exception as e:
        logger.error(f"程序运行失败: {e}")
        print(f"错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()