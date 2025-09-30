"""
文件监控主程序
监控CSV文件变化并发送邮件通知
"""

import json
import logging
import time
import sys
from typing import Dict, Set

from csv_monitor import CSVMonitor



class FileMonitor:
    
    def __init__(self, config_file: str = "config.json", once_mode: bool = False):
        """
        初始化文件监控器
        
        Args:
            config_file: 配置文件路径
            once_mode: 是否为单次检查模式
        """
        self.config = self._load_config(config_file)
        self.logger = self._setup_logging()

        self.csv_monitor = CSVMonitor(self.config['csv_file_path'], once_mode=once_mode)
        self.logger.info("文件监控系统初始化完成")
    
    def _load_config(self, config_file: str) -> Dict:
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
    
    def _setup_logging(self) -> logging.Logger:
        """
        设置日志记录
        
        Returns:
            logger
        """
        log_level = getattr(logging, self.config.get('log_level', 'INFO').upper())
        
        # 清除现有的handlers
        root_logger = logging.getLogger()
        root_logger.handlers.clear()
        
        # 设置新的handlers
        file_handler = logging.FileHandler('file_monitor.log', encoding='utf-8')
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
    
    
    def _check_csv_monitor(self) -> Set[str]:
        """
        检查CSV文件监控器
        
        Returns:
            发生变化的acct_code集合
        """
        try:
            # 检查CSV文件变化
            csv_changes = self.csv_monitor.check_changes()
            if csv_changes:
                self.logger.info(f"CSV监控发现变化: {csv_changes}")
                return csv_changes
            
        except Exception as e:
            self.logger.error(f"检查CSV监控器时发生错误: {e}")
        
        return set()
    
    def run_once(self) -> int:
        """
        执行一次监控检查
        
        Returns:
            处理的acct_code数量
        """
        try:
            # 检查CSV文件变化（监控器内部会直接处理变化的acct_code）
            changed_codes = self._check_csv_monitor()
            
            if not changed_codes:
                self.logger.debug("未检测到任何变化")
                return 0
                
            self.logger.info(f"本次检查检测到 {len(changed_codes)} 个acct_code变化，已由监控器内部处理")
            return len(changed_codes)
            
        except Exception as e:
            self.logger.error(f"执行监控检查时发生错误: {e}")
            return 0
    
    def run_continuous(self):
        """持续运行监控"""
        check_interval = self.config.get('check_interval', 1)
        
        self.logger.info(f"开始持续监控，检查间隔: {check_interval}秒")
        
        try:
            while True:
                self.run_once()
                time.sleep(check_interval)
                
        except KeyboardInterrupt:
            self.logger.info("收到中断信号，停止监控")
        except Exception as e:
            self.logger.error(f"持续监控时发生错误: {e}")
            raise


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='文件监控系统')
    parser.add_argument('--config', default='config.json', 
                       help='配置文件路径 (默认: config.json)')
    parser.add_argument('--once', action='store_true', 
                       help='只执行一次检查')
    
    args = parser.parse_args()
    
    try:
        monitor = FileMonitor(args.config, once_mode=args.once)
        
        if args.once:
            processed_count = monitor.run_once()
            print(f"处理了 {processed_count} 个acct_code")
        else:
            monitor.run_continuous()
            
    except Exception as e:
        logging.error(f"程序运行失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()