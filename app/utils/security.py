import re as re_module


def sanitize_html(html_content):
    """移除HTML中的危险内容，防止XSS攻击"""
    if not html_content:
        return html_content
    # 1. 移除 <script> 标签及其内容
    html_content = re_module.sub(r'<script[^>]*>[\s\S]*?</script>', '', html_content, flags=re_module.IGNORECASE)
    # 2. 移除所有 on* 事件处理属性
    html_content = re_module.sub(r'\s+on\w+\s*=\s*["\'][^"\']*["\']', '', html_content, flags=re_module.IGNORECASE)
    # 3. 移除 javascript: 和 vbscript: 链接
    html_content = re_module.sub(r'href\s*=\s*["\']\s*javascript\s*:', 'href="#', html_content, flags=re_module.IGNORECASE)
    html_content = re_module.sub(r'href\s*=\s*["\']\s*vbscript\s*:', 'href="#', html_content, flags=re_module.IGNORECASE)
    # 4. 移除 <iframe> <embed> <object> 等嵌入式标签
    html_content = re_module.sub(r'<iframe[^>]*>[\s\S]*?</iframe>', '', html_content, flags=re_module.IGNORECASE)
    html_content = re_module.sub(r'<embed[^>]*>[\s\S]*?</embed>', '', html_content, flags=re_module.IGNORECASE)
    html_content = re_module.sub(r'<object[^>]*>[\s\S]*?</object>', '', html_content, flags=re_module.IGNORECASE)
    return html_content
