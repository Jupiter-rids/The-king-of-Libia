import sys
import os

# 添加 src 目录到 Python 路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.app import create_app
from src.database import init_db

# 创建Flask应用
app = create_app()

if __name__ == '__main__':
    with app.app_context():
        init_db()
        print("数据库初始化完成")
        print("联系人数据表已创建")

    print("启动通讯录后端服务...")
    print("访问地址: http://localhost:5000")
    print("API地址: http://localhost:5000/api/contacts")
    app.run(debug=True, host='0.0.0.0', port=5000)