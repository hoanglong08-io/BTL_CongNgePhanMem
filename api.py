from flask import request, jsonify
from db import app, db
from flask_login import current_user
import dao
import requests
import os
from dotenv import load_dotenv
from model import UserRoles

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def lay_du_lieu_quan():
    """Lấy danh sách phòng và menu từ DB nạp vào prompt cho AI."""
    try:
        rooms = dao.get_rooms()
        ds_phong = "\n".join([
            f"- {r.TENPHONG} ({r.LOAIPHONG}), sức chứa {r.SUCCHUA} người, giá {float(r.GIATHEOGIO):,.0f} VNĐ/giờ, trạng thái: {r.TRANGTHAI}"
            for r in rooms
        ])
    except Exception:
        ds_phong = "Chưa lấy được danh sách phòng."

    try:
        menu = dao.get_menu_grouped()
        ds_menu = ""
        for loai, mon_list in menu.items():
            ds_menu += f"\n[{loai}]\n"
            for m in mon_list:
                ds_menu += f"- {m.TENDV}: {float(m.GIA):,.0f} VNĐ (còn {m.TONKHO})\n"
    except Exception:
        ds_menu = "Chưa lấy được menu."

    return ds_phong, ds_menu

'''kiểm tra quyền đăng nhập'''
def check_quyen(madat):
    if not current_user.is_authenticated:
        return None,(jsonify({"status":401,"mesage":"Vui lòng đăng nhập"}),401)

    don=dao.get_booking_by_id(madat)
    if not don:
        return None,(jsonify({"status":404,"message":"Không tìm thấy đơn đặt phòng"}),404)
    #Nhân viên và chủ quán được thao tác trên mọi phòng
    if current_user.role in [UserRoles.STAFF,UserRoles.OWNER]:
        return don,None
    #Khách hàng chỉ được thao tác trên đơn của mình
    maKh=int(current_user.id[3:])
    if don.MAKH != maKh:
        return None,(jsonify({"status":403,"message":'Không có quyêền thao tác trên đơn này'}),403)
    return don,None


@app.route("/api/rooms/search",methods=["GET"])
def api_search_rooms():
    start=request.args.get("start")
    end=request.args.get("end")
    room_type=request.args.get("room_type")
    guest=request.args.get("guest")

    rooms=dao.search_room(start,end,room_type,guest)
    result=[]
    for r in rooms:
        result.append({
            "maphong": r.MAPHONG,
            "tenphong": r.TENPHONG,
            "loaiphong": r.LOAIPHONG,
            "succhua": r.SUCCHUA,
            "giatheogio": float(r.GIATHEOGIO),
            "trangthai": r.TRANGTHAI
        })
    return jsonify({"status":200,"count":len(result),"data":result})


@app.route('/api/bookings/<int:id>', methods=['post'])
def api_booking(id):
    if not current_user.is_authenticated:
        return jsonify({"status": 401, "message": "Vui lòng đăng nhập!"})

    data = request.json
    print("Data",data)
    start = data.get("book_start")
    end = data.get("book_end")
    sl = data.get("book_guests")
    phone = data.get("customer_phone") or None
    name = data.get("customer_name") or None

    makh = None
    if current_user.role == UserRoles.CLIENT:
        makh = int(current_user.id[3:])
    elif current_user.role in [UserRoles.OWNER, UserRoles.STAFF]:
        makh = dao.get_or_create_walkin_customer(name=name, phone=phone)

    if not start or not end or not sl:
        return jsonify({"status": 400, "message": "Vui lòng nhập đầy đủ thông tin!"})

    if start >= end:
        return jsonify({"status": 400, "message": "Giờ kết thúc phải lớn hơn giờ bắt đầu!"})

    message, is_done = dao.confirm_booking(start=start, end=end, maphong=id, guests=sl, makh=makh)
    print(is_done, makh)
    luot = dao.dem_luot_trong_thang(makh)
    vouchers = dao.dem_voucher(makh=makh)

    if is_done:
        print(message)
        if current_user.role in [UserRoles.STAFF, UserRoles.OWNER]:
            return jsonify({"status": 200, "redirect_url": "/reception"})
        return jsonify({"status": 200, "redirect_url": "/my_bookings"})

    return jsonify({"status": 400, "message": message})


@app.route("/api/orders/<int:madat>/items/<madv>/add",methods=["POST"])
def api_order_add(madat,madv):
    don, loi_quyen=check_quyen(madat)
    if loi_quyen:
        return loi_quyen
    data=request.get_json(silent=True)or{}
    try:
        so_luong=int(data.get("so_luong",1))
    except (TypeError,ValueError):
        return jsonify({"status":400,"message":"Số lượng không hợp lệ!"}),400
    if so_luong<=0:
        return jsonify({"status":400,"message":"Số lượng phải lớn hơn 0"}),400
    nv=current_user if current_user.is_authenticated else None
    ok, msg=dao.add_service(madat,madv,so_luong,nv=nv)
    if ok:
        don=dao.get_booking_by_id(madat)
        items=dao.get_mon_da_goi(don)
        tong=float(dao.tinh_tong_dich_vu(items))
        return jsonify({"status":200,"message":msg,"tong_dich_vu":tong})
    return jsonify({"status":400,"message":msg}),400

@app.route("/api/orders/<int:madat>/items/<madv>/remove",methods=["delete"])
def api_remove_item(madat,madv):
    don, loi_quyen=check_quyen(madat)
    if loi_quyen:
        return loi_quyen
    ok, loi=dao.remove_service(madat,madv)
    if ok:
        don=dao.get_booking_by_id(madat)
        items=dao.get_mon_da_goi(don)
        tong=float(dao.tinh_tong_dich_vu(items))
        return jsonify({"status":200, "message":"Đã hủy món","tong_dich_vu":tong})
    return jsonify({"status":400,"message":loi}),400

@app.route("/api/chat",methods=["POST"])
def api_chat():
    data=request.get_json(silent=True) or {}
    user_msg=(data.get("message")or "").strip()
    if not(user_msg):
        return jsonify({"reply":"Bạn muốn hỏi gì về dịch vụ của chúng tôi?"})
    ds_phong, ds_mon=lay_du_lieu_quan()
    system_prompt=(
        "Bạn là nhân viên tư vấn ảo của ứng dụng đặt phòng Karaoke"
        "Trả lời ngắn gọn dựa vào dữ liệu bên dưới"
        f"DANH SÁCH PHÒNG:\n{ds_phong}\n{ds_mon}\n"
        f"MENU:\n{ds_mon}\n"
        "Nếu khách hỏi ngoài dữ liệu thì lịch sự hẹn nhân viên hỗ trợ"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={GEMINI_API_KEY}"
    payload={"system_instruction": {"parts": [{"text": system_prompt}]},
             "contents":[{"role":"user","parts":[{"text":user_msg}]}]}
    try:
        resp=requests.post(url,json=payload,timeout=15)
        resp.raise_for_status()
        result=resp.json()
        reply=result["candidates"][0]["content"]["parts"][0]["text"]
        return jsonify({"reply":reply})
    except Exception as e:
        print("lỗi Gemini API:",repr(e))
        detail=''
        if hasattr(e,"reponse")and e.reponse is not None:
            detail=e.reponse.text
            print("Chi tiết:",detail)
        return jsonify({"reply":f"Lỗi: {e}"}),500