"""
模拟处理脚本
接收acct_code参数，执行处理逻辑并发送邮件通知
"""

import argparse
import sys
import json
import smtplib
import logging
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path


def load_email_config():
    """加载邮件配置"""
    try:
        config_path = Path('config.json')
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                return config.get('email', {})
        else:
            logging.warning("配置文件不存在，使用默认邮件配置")
            return {}
    except Exception as e:
        logging.error(f"加载邮件配置失败: {e}")
        return {}


def send_email_notification(acct_code: str, result: str, is_error: bool = False):
    """
    发送邮件通知
    
    Args:
        acct_code: 账户代码
        result: 处理结果
        is_error: 是否为错误通知
    """
    email_config = load_email_config()
    
    # 检查配置是否完整
    required_fields = ['smtp_server', 'smtp_port', 'sender_email', 'sender_password', 'recipient_email']
    if not all(email_config.get(field) for field in required_fields):
        logging.warning("邮件配置不完整，跳过邮件发送")
        logging.info("请检查config.json中的email配置，支持Gmail、Outlook、QQ邮箱、163邮箱等SMTP服务器")
        return False
    
    try:
        # 创建邮件对象
        msg = MIMEMultipart()
        msg['From'] = email_config['sender_email']
        msg['To'] = email_config['recipient_email']
        
        if is_error:
            msg['Subject'] = f"文件监控处理错误 - {acct_code}"
            body = f"""
            文件监控系统错误通知
            
            账户代码: {acct_code}
            错误信息: {result}
            处理状态: 失败
            
            请检查系统日志以获取更多详细信息。
            此邮件由文件监控系统自动发送。
            """.strip()
        else:
            msg['Subject'] = f"文件监控处理结果 - {acct_code}"
            body = f"""
            文件监控系统处理结果通知
            
            账户代码: {acct_code}
            处理时间: {result}
            处理状态: 完成
            
            此邮件由文件监控系统自动发送。
            """.strip()
        
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        # 连接SMTP服务器并发送邮件
        with smtplib.SMTP(email_config['smtp_server'], email_config['smtp_port']) as server:
            server.starttls()  # 启用TLS加密
            server.login(email_config['sender_email'], email_config['sender_password'])
            
            text = msg.as_string()
            # 发送邮件，忽略某些SMTP服务器的非标准响应码
            try:
                server.sendmail(email_config['sender_email'], email_config['recipient_email'], text)
            except smtplib.SMTPRecipientsRefused as e:
                # 收件人被拒绝
                logging.error(f"收件人被拒绝 - acct_code: {acct_code}, 错误: {e}")
                return False
            except smtplib.SMTPDataError as e:
                # 邮件数据错误
                logging.error(f"邮件数据错误 - acct_code: {acct_code}, 错误: {e}")
                return False
            except Exception as e:
                # 检查是否是QQ邮箱等服务器的非标准响应码问题
                error_str = str(e)
                error_repr = repr(e)
                logging.info(f"邮件发送异常详情 - acct_code: {acct_code}, 错误字符串: '{error_str}', 错误repr: '{error_repr}'")
                
                # 更宽泛的检测模式，包括各种可能的非标准响应码格式
                if ("(-1," in error_str or 
                    "b'\\x00\\x00\\x00'" in error_str or 
                    "(-1, b'" in error_str or
                    "(-1," in error_repr or
                    "b'\\x00\\x00\\x00'" in error_repr or
                    "\\x00\\x00\\x00" in error_str or
                    "\\x00\\x00\\x00" in error_repr):
                    # QQ邮箱等服务器可能返回非标准响应码，但邮件实际发送成功
                    logging.warning(f"SMTP服务器返回非标准响应码，但邮件可能已发送成功 - acct_code: {acct_code}")
                    logging.info(f"邮件发送成功 - acct_code: {acct_code}")
                    return True
                else:
                    # 其他真正的错误
                    logging.error(f"发送邮件失败 - acct_code: {acct_code}, 错误: {e}")
                    return False
        
        logging.info(f"邮件发送成功 - acct_code: {acct_code}")
        return True
        
    except smtplib.SMTPAuthenticationError as e:
        logging.error(f"SMTP认证失败 - acct_code: {acct_code}, 错误: {e}")
        return False
    except smtplib.SMTPConnectError as e:
        logging.error(f"SMTP连接失败 - acct_code: {acct_code}, 错误: {e}")
        return False
    except Exception as e:
        # 检查是否是QQ邮箱等服务器的非标准响应码问题
        error_str = str(e)
        error_repr = repr(e)
        logging.info(f"外层邮件发送异常详情 - acct_code: {acct_code}, 错误字符串: '{error_str}', 错误repr: '{error_repr}'")
        
        # 更宽泛的检测模式，包括各种可能的非标准响应码格式
        if ("(-1," in error_str or 
            "b'\\x00\\x00\\x00'" in error_str or 
            "(-1, b'" in error_str or
            "(-1," in error_repr or
            "b'\\x00\\x00\\x00'" in error_repr or
            "\\x00\\x00\\x00" in error_str or
            "\\x00\\x00\\x00" in error_repr):
            # QQ邮箱等服务器可能返回非标准响应码，但邮件实际发送成功
            logging.warning(f"SMTP服务器返回非标准响应码，但邮件可能已发送成功 - acct_code: {acct_code}")
            logging.info(f"邮件发送成功 - acct_code: {acct_code}")
            return True
        else:
            # 其他真正的错误
            logging.error(f"发送邮件失败 - acct_code: {acct_code}, 错误: {e}")
            return False


def process_acct_code(acct_code: str) -> tuple[bool, str]:
    """
    处理acct_code的模拟逻辑
    
    Args:
        acct_code: 账户代码
        
    Returns:
        (是否成功, 处理结果字符串)
    """
    try:
        # 模拟处理逻辑.....

        import time
        time.sleep(0.1)
        
        # 生成时间戳
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 返回处理结果
        result = f"[{timestamp}] 处理完成：acct_code={acct_code}"
        
        return True, result
        
    except Exception as e:
        error_msg = f"处理acct_code {acct_code} 时发生错误: {e}"
        return False, error_msg


def main():
    parser = argparse.ArgumentParser(description='模拟处理脚本')
    parser.add_argument('-a', '--acct_code', required=True, 
                       help='账户代码')
    
    args = parser.parse_args()
    
    try:
        success, result = process_acct_code(args.acct_code)
        
        if success:
            print(result)
            
            # 发送成功通知邮件
            email_sent = send_email_notification(args.acct_code, result, is_error=False)
            if email_sent:
                print(f"DEBUG: 处理acct_code {args.acct_code} 成功，邮件发送成功", file=sys.stderr)
            else:
                print(f"DEBUG: 处理acct_code {args.acct_code} 成功，但邮件发送失败", file=sys.stderr)
        else:
            # 错误信息
            print(result, file=sys.stderr)
            
            # 发送错误通知邮件
            email_sent = send_email_notification(args.acct_code, result, is_error=True)
            if email_sent:
                print(f"DEBUG: 处理acct_code {args.acct_code} 失败，错误邮件发送成功", file=sys.stderr)
            else:
                print(f"DEBUG: 处理acct_code {args.acct_code} 失败，错误邮件发送失败", file=sys.stderr)
            
            sys.exit(1)
        
    except Exception as e:
        error_msg = f"处理acct_code {args.acct_code} 时发生异常: {e}"
        print(error_msg, file=sys.stderr)
        
        # 发送异常通知邮件
        send_email_notification(args.acct_code, error_msg, is_error=True)
        sys.exit(1)


if __name__ == "__main__":
    main()