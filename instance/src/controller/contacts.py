from flask import Blueprint, request, jsonify, send_file
from src.models import Contact
from src.database import db
import pandas as pd
import io
from datetime import datetime

# 创建蓝图
contacts_bp = Blueprint('contacts', __name__)


@contacts_bp.route('/contacts', methods=['GET'])
def get_all_contacts():
    """
    获取所有联系人
    """
    try:
        contacts = Contact.query.all()
        return jsonify({
            'success': True,
            'data': [contact.to_dict() for contact in contacts],
            'total': len(contacts)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取联系人列表失败: {str(e)}'
        }), 500


@contacts_bp.route('/contacts/<int:contact_id>', methods=['GET'])
def get_contact(contact_id):
    """
    根据ID获取单个联系人
    """
    try:
        contact = Contact.query.get(contact_id)
        if not contact:
            return jsonify({
                'success': False,
                'message': '联系人不存在'
            }), 404

        return jsonify({
            'success': True,
            'data': contact.to_dict()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取联系人详情失败: {str(e)}'
        }), 500


@contacts_bp.route('/contacts', methods=['POST'])
def add_contact():
    """
    添加新联系人
    """
    try:
        data = request.get_json()

        # 验证必填字段
        if not data.get('name') or not data.get('phone'):
            return jsonify({
                'success': False,
                'message': '姓名和电话为必填项'
            }), 400

        # 检查电话是否已存在
        existing_contact = Contact.query.filter_by(phone=data['phone']).first()
        if existing_contact:
            return jsonify({
                'success': False,
                'message': '该电话号码已存在'
            }), 400

        # 创建新联系人
        new_contact = Contact(
            name=data['name'],
            phone=data['phone'],
            email=data.get('email', ''),
            address=data.get('address', ''),
            notes=data.get('notes', ''),
            category=data.get('category', '未分类')
        )

        db.session.add(new_contact)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': '联系人添加成功',
            'data': new_contact.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'添加联系人失败: {str(e)}'
        }), 500


@contacts_bp.route('/contacts/<int:contact_id>', methods=['PUT'])
def update_contact(contact_id):
    """
    更新联系人信息
    """
    try:
        # 从数据库读取联系人
        contact = Contact.query.get(contact_id)
        if not contact:
            return jsonify({
                'success': False,
                'message': '联系人不存在'
            }), 404

        data = request.get_json()

        # 验证必要字段
        if not data.get('name') or not data.get('phone'):
            return jsonify({
                'success': False,
                'message': '姓名和电话为必填项'
            }), 400

        # 检查电话是否被其他联系人使用（排除自己）
        if data.get('phone') != contact.phone:
            existing_contact = Contact.query.filter_by(phone=data['phone']).first()
            if existing_contact and existing_contact.id != contact_id:
                return jsonify({
                    'success': False,
                    'message': '该电话号码已被其他联系人使用'
                }), 400

        # 更新所有字段
        contact.name = data.get('name', '')
        contact.phone = data.get('phone', '')
        contact.email = data.get('email', '')
        contact.address = data.get('address', '')
        contact.notes = data.get('notes', '')
        contact.category = data.get('category', '未分类')

        db.session.commit()

        # 重新查询确保数据最新
        updated_contact = Contact.query.get(contact_id)

        return jsonify({
            'success': True,
            'message': '联系人更新成功',
            'data': updated_contact.to_dict()
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新联系人失败: {str(e)}'
        }), 500


@contacts_bp.route('/contacts/<int:contact_id>', methods=['DELETE'])
def delete_contact(contact_id):
    """
    删除联系人
    """
    try:
        contact = Contact.query.get(contact_id)
        if not contact:
            return jsonify({
                'success': False,
                'message': '联系人不存在'
            }), 404

        contact_name = contact.name
        db.session.delete(contact)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'联系人 "{contact_name}" 删除成功'
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'删除联系人失败: {str(e)}'
        }), 500


# ============================ 新增：导入导出功能 ============================

@contacts_bp.route('/contacts/export', methods=['GET'])
def export_contacts():
    """
    导出所有联系人到Excel文件
    """
    try:
        contacts = Contact.query.all()

        # 转换为pandas DataFrame
        data = []
        for contact in contacts:
            data.append({
                '姓名': contact.name,
                '电话': contact.phone,
                '邮箱': contact.email if contact.email else '',
                '地址': contact.address if contact.address else '',
                '备注': contact.notes if contact.notes else '',
                '分类': contact.category if contact.category else '未分类',
                '创建时间': contact.created_at.strftime('%Y-%m-%d %H:%M:%S') if contact.created_at else '',
                '更新时间': contact.updated_at.strftime('%Y-%m-%d %H:%M:%S') if contact.updated_at else ''
            })

        df = pd.DataFrame(data)

        # 创建Excel文件
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='通讯录', index=False)

            # 自动调整列宽
            worksheet = writer.sheets['通讯录']
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width

        output.seek(0)

        # 生成文件名
        filename = f"通讯录_导出_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'导出失败: {str(e)}'
        }), 500


@contacts_bp.route('/contacts/import', methods=['POST'])
def import_contacts():
    """
    从Excel文件导入联系人
    """
    try:
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'message': '请选择要导入的文件'
            }), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({
                'success': False,
                'message': '请选择要导入的文件'
            }), 400

        if not file.filename.endswith(('.xlsx', '.xls')):
            return jsonify({
                'success': False,
                'message': '只支持Excel文件 (.xlsx, .xls)'
            }), 400

        # 读取Excel文件
        try:
            df = pd.read_excel(file, dtype=str)
        except Exception as e:
            return jsonify({
                'success': False,
                'message': f'文件读取失败: {str(e)}'
            }), 400

        # 验证必要的列
        required_columns = ['姓名', '电话']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            return jsonify({
                'success': False,
                'message': f'Excel文件缺少必要的列: {", ".join(missing_columns)}'
            }), 400

        # 处理导入数据
        imported_count = 0
        updated_count = 0
        errors = []

        for index, row in df.iterrows():
            try:
                name = str(row['姓名']).strip() if pd.notna(row['姓名']) else ''
                phone = str(row['电话']).strip() if pd.notna(row['电话']) else ''

                if not name or not phone:
                    errors.append(f"第{index + 2}行: 姓名和电话不能为空")
                    continue

                # 检查是否已存在相同电话的联系人
                existing_contact = Contact.query.filter_by(phone=phone).first()

                if existing_contact:
                    # 更新现有联系人
                    existing_contact.name = name
                    existing_contact.email = str(row['邮箱']).strip() if pd.notna(
                        row.get('邮箱')) else existing_contact.email
                    existing_contact.address = str(row['地址']).strip() if pd.notna(
                        row.get('地址')) else existing_contact.address
                    existing_contact.notes = str(row['备注']).strip() if pd.notna(
                        row.get('备注')) else existing_contact.notes
                    existing_contact.category = str(row['分类']).strip() if pd.notna(
                        row.get('分类')) else existing_contact.category
                    updated_count += 1
                else:
                    # 创建新联系人
                    new_contact = Contact(
                        name=name,
                        phone=phone,
                        email=str(row['邮箱']).strip() if pd.notna(row.get('邮箱')) else '',
                        address=str(row['地址']).strip() if pd.notna(row.get('地址')) else '',
                        notes=str(row['备注']).strip() if pd.notna(row.get('备注')) else '',
                        category=str(row['分类']).strip() if pd.notna(row.get('分类')) else '未分类'
                    )
                    db.session.add(new_contact)
                    imported_count += 1

            except Exception as e:
                errors.append(f"第{index + 2}行: {str(e)}")

        # 提交所有更改
        db.session.commit()

        message = f"导入完成: 新增{imported_count}个联系人, 更新{updated_count}个联系人"
        if errors:
            message += f", 有{len(errors)}个错误"

        return jsonify({
            'success': True,
            'message': message,
            'data': {
                'imported': imported_count,
                'updated': updated_count,
                'errors': errors[:10]  # 只返回前10个错误
            }
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'导入失败: {str(e)}'
        }), 500


@contacts_bp.route('/contacts/template', methods=['GET'])
def download_template():
    """
    下载导入模板
    """
    try:
        # 创建模板数据
        template_data = [
            {
                '姓名': '张三',
                '电话': '13800138000',
                '邮箱': 'zhangsan@example.com',
                '地址': '北京市朝阳区',
                '备注': '大学同学',
                '分类': '朋友',
                '创建时间': '',
                '更新时间': ''
            },
            {
                '姓名': '李四',
                '电话': '13900139000',
                '邮箱': 'lisi@example.com',
                '地址': '上海市浦东新区',
                '备注': '工作伙伴',
                '分类': '同事',
                '创建时间': '',
                '更新时间': ''
            }
        ]

        df = pd.DataFrame(template_data)

        # 创建Excel文件
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='通讯录模板', index=False)

            # 添加说明
            worksheet = writer.sheets['通讯录模板']
            worksheet.insert_rows(0)
            worksheet['A1'] = '说明: 请勿修改第一行，只填写联系人数据。姓名和电话为必填项。'

            # 自动调整列宽
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width

        output.seek(0)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='通讯录导入模板.xlsx'
        )

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'下载模板失败: {str(e)}'
        }), 500