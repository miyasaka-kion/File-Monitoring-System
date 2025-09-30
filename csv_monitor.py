"""
CSV文件监控模块
负责监控CSV文件的变化，检测非acct_code列的修改
"""

import pandas as pd
import os
import hashlib
import subprocess
import sys
import logging
import json
from typing import Dict, Set, Optional


class CSVMonitor:
    """CSV文件监控类"""
    
    def __init__(self, csv_file_path: str, once_mode: bool = False):
        """
        初始化CSV监控器
        
        Args:
            csv_file_path: CSV文件路径
            once_mode: 是否为单次检查模式
        """
        self.csv_file_path = csv_file_path
        self.file_hash = None
        self.last_data = None
        self.once_mode = once_mode
        self.state_file = f".{os.path.basename(csv_file_path)}_monitor_state.json"
        self.logger = logging.getLogger(__name__)
        self._load_state()
        self._initialize_file_state()
    
    def _initialize_file_state(self):
        """初始化文件状态"""
        try:
            if os.path.exists(self.csv_file_path):
                # 只有在没有状态文件时才初始化状态
                if not os.path.exists(self.state_file):
                    self.file_hash = self._calculate_file_hash()
                    self.last_data = self._load_csv_data()
                self.logger.info(f"CSV文件监控初始化完成: {self.csv_file_path}")
            else:
                self.logger.warning(f"CSV文件不存在: {self.csv_file_path}")
        except Exception as e:
            self.logger.error(f"初始化CSV文件状态失败: {e}")
    
    def _load_state(self):
        """从状态文件加载监控状态"""
        try:
            if os.path.exists(self.state_file):
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    state = json.load(f)
                    self.file_hash = state.get('file_hash')
                    # 加载保存的数据状态
                    if 'last_data' in state:
                        import pandas as pd
                        self.last_data = pd.DataFrame(state['last_data'])
                        self.logger.debug(f"从状态文件加载数据状态: {len(self.last_data)}行")
                    else:
                        self.last_data = None
                    self.logger.debug(f"从状态文件加载监控状态: {self.state_file}")
            else:
                self.logger.debug("状态文件不存在，使用空状态")
        except Exception as e:
            self.logger.warning(f"加载状态文件失败: {e}")
            self.file_hash = None
            self.last_data = None
    
    def _save_state(self):
        """保存监控状态到文件"""
        try:
            state = {
                'file_hash': self.file_hash,
                'last_update': __import__('time').time()
            }
            # 如果last_data存在，保存一个简化的数据状态用于比较
            if self.last_data is not None:
                # 只保存acct_code和关键列的数据，用于比较
                simplified_data = self.last_data[['acct_code'] + [col for col in self.last_data.columns if col != 'acct_code']].to_dict('records')
                state['last_data'] = simplified_data
            
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
            self.logger.debug(f"保存监控状态到文件: {self.state_file}")
        except Exception as e:
            self.logger.warning(f"保存状态文件失败: {e}")
    
    def _calculate_file_hash(self) -> str:
        """计算文件哈希值"""
        try:
            with open(self.csv_file_path, 'rb') as f:
                content = f.read()
                return hashlib.md5(content).hexdigest()
        except Exception as e:
            self.logger.error(f"计算文件哈希失败: {e}")
            return ""
    
    def _load_csv_data(self) -> Optional[pd.DataFrame]:
        """加载CSV数据"""
        try:
            df = pd.read_csv(self.csv_file_path)
            self.logger.debug(f"成功加载CSV数据，共{len(df)}行")
            return df
        except Exception as e:
            self.logger.error(f"加载CSV数据失败: {e}")
            return None
    
    def check_changes(self) -> Set[str]:
        """
        检查CSV文件变化并处理变化的acct_code
        
        Returns:
            发生变化的acct_code集合
        """
        changed_acct_codes = set()
        
        try:
            # 检查文件是否存在
            if not os.path.exists(self.csv_file_path):
                self.logger.warning(f"CSV文件不存在: {self.csv_file_path}")
                return changed_acct_codes
            
            # 计算当前文件哈希
            current_hash = self._calculate_file_hash()
            
            # 如果文件哈希没有变化，说明文件没有修改
            if current_hash == self.file_hash:
                # 即使没有变化，也要保存状态（确保状态文件存在）
                self._save_state()
                return changed_acct_codes
            
            # 文件发生了变化，加载新数据
            current_data = self._load_csv_data()
            if current_data is None:
                return changed_acct_codes
            
            # 检查是否有acct_code列
            if 'acct_code' not in current_data.columns:
                self.logger.error("CSV文件中没有找到acct_code列")
                return changed_acct_codes
            
            # 比较数据变化
            if self.last_data is not None:
                # 有历史数据，比较变化
                changed_acct_codes = self._compare_data_changes(self.last_data, current_data)
            else:
                # 第一次加载，在once_mode下不处理任何acct_code
                if self.once_mode:
                    self.logger.info("首次加载CSV文件，但once模式下不处理任何acct_code")
                    changed_acct_codes = set()
                else:
                    # 非once模式，记录所有acct_code
                    changed_acct_codes = set(current_data['acct_code'].tolist())
                    self.logger.info(f"首次加载CSV文件，发现{len(changed_acct_codes)}个acct_code")
            
            # 更新状态
            self.file_hash = current_hash
            self.last_data = current_data.copy()
            
            # 保存状态到文件
            self._save_state()
            
            if changed_acct_codes:
                self.logger.info(f"检测到CSV文件变化，影响的acct_code: {changed_acct_codes}")
                # 处理每个变化的acct_code
                self._process_changed_codes(changed_acct_codes)
            
        except Exception as e:
            self.logger.error(f"检查CSV文件变化时发生错误: {e}")
        
        return changed_acct_codes
    
    def _process_changed_codes(self, acct_codes: Set[str]):
        """
        处理变化的acct_code
        
        Args:
            acct_codes: 发生变化的acct_code集合
        """
        for acct_code in acct_codes:
            try:
                self.logger.info(f"处理CSV变化检测到的acct_code: {acct_code}")
                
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
    
    def _compare_data_changes(self, old_data: pd.DataFrame, new_data: pd.DataFrame) -> Set[str]:
        """
        比较新旧数据的变化
        
        Args:
            old_data: 旧数据
            new_data: 新数据
            
        Returns:
            发生变化的acct_code集合
        """
        changed_acct_codes = set()
        
        try:
            # 获取所有acct_code
            old_acct_codes = set(old_data['acct_code'].tolist())
            new_acct_codes = set(new_data['acct_code'].tolist())
            
            # 检查新增的acct_code
            new_codes = new_acct_codes - old_acct_codes
            if new_codes:
                changed_acct_codes.update(new_codes)
                self.logger.info(f"发现新增的acct_code: {new_codes}")
            
            # 检查现有acct_code的数据变化
            common_codes = old_acct_codes & new_acct_codes
            
            for acct_code in common_codes:
                old_row = old_data[old_data['acct_code'] == acct_code].iloc[0]
                new_row = new_data[new_data['acct_code'] == acct_code].iloc[0]
                
                # 比较非acct_code列的变化
                non_acct_code_columns = [col for col in old_data.columns if col != 'acct_code']
                
                for col in non_acct_code_columns:
                    if col in new_data.columns:
                        old_value = old_row[col]
                        new_value = new_row[col]
                        
                        # 处理NaN值比较
                        if pd.isna(old_value) and pd.isna(new_value):
                            continue
                        elif pd.isna(old_value) or pd.isna(new_value):
                            changed_acct_codes.add(acct_code)
                            self.logger.debug(f"acct_code {acct_code} 的列 {col} 从 {old_value} 变为 {new_value}")
                            break
                        elif str(old_value) != str(new_value):
                            changed_acct_codes.add(acct_code)
                            self.logger.debug(f"acct_code {acct_code} 的列 {col} 从 {old_value} 变为 {new_value}")
                            break
            
        except Exception as e:
            self.logger.error(f"比较数据变化时发生错误: {e}")
        
        return changed_acct_codes