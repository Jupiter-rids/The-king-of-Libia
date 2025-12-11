from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db():
    """
    初始化数据库，创建所有表并添加示例数据
    """
    # 先创建所有表
    db.create_all()

    # 检查是否需要添加示例数据
    try:
        from src.models import Contact
        if not Contact.query.first():
            sample_contacts = [
                Contact(
                    name='张三',
                    phone='13800138000',
                    email='zhangsan@example.com',
                    address='北京市朝阳区',
                    notes='大学同学，关系很好',
                    category='朋友'
                ),
                Contact(
                    name='李四',
                    phone='13900139000',
                    email='lisi@example.com',
                    address='上海市浦东新区',
                    notes='工作伙伴，项目合作方',
                    category='同事'
                ),
                Contact(
                    name='王五',
                    phone='13600136000',
                    email='wangwu@example.com',
                    address='广州市天河区',
                    notes='亲戚，表弟',
                    category='家人'
                ),
                Contact(
                    name='赵六',
                    phone='13700137000',
                    email='zhaoliu@example.com',
                    address='深圳市南山区',
                    notes='高中同学',
                    category='同学'
                ),
                Contact(
                    name='钱七',
                    phone='13500135000',
                    email='qianqi@example.com',
                    address='杭州市西湖区',
                    notes='重要客户',
                    category='客户'
                )
            ]

            db.session.bulk_save_objects(sample_contacts)
            db.session.commit()
            print("示例数据添加完成")
    except Exception as e:
        print(f"添加示例数据时出错: {e}")
        db.session.rollback()