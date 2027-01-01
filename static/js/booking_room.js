function searchRoom() {
    let start = document.getElementById("searchStart").value;
    let end = document.getElementById("searchEnd").value;
    let guest = document.getElementById("searchGuests").value;
    let roomType = document.getElementById("searchType").value;

    let url = `/api/rooms/search?start=${encodeURIComponent(start)}
                &end=${encodeURIComponent(end)}
                &guest=${encodeURIComponent(guest)}&room_type=${encodeURIComponent(roomType)}`;

    fetch(url, {
        method: "get"
    }).then(res => res.json()).then(data => {
        console.log(data);
        if (data.status === 200)
            window.location.href = `/?start_hour=${encodeURIComponent(start)}&end_hour=${encodeURIComponent(end)}&guests=${encodeURIComponent(guest)}&type=${encodeURIComponent(roomType)}`;
        else
            alert(data.message || "ERROR");
    });
}

function showBookingAlert(msg) {
    let alertBox = document.getElementById("bookingAlert");
    if (alertBox) {
        alertBox.className = "alert alert-danger py-2 small mb-3";
        alertBox.textContent = msg;
    } else {
        alert(msg);
    }
}

function bookRoom(roomId) {
    let start = document.getElementById("bookStart").value;
    let end = document.getElementById("bookEnd").value;
    let guests = parseInt(document.getElementById("bookGuests").value);
    if (start >= end) {
        showBookingAlert("Giờ kết thúc phải lớn hơn giờ bắt đầu!");
        return;
    }
    let body = {
        "book_start": start,
        "book_end": end,
        "book_guests": guests
    };

    let phone = document.getElementById("customerPhone");
    let name = document.getElementById("customerName");
    if (phone && name) {
        body["customer_phone"] = phone.value.trim();
        body["customer_name"] = name.value.trim();
    }
    fetch(`/api/bookings/${roomId}`, {
        method: "post",
        body: JSON.stringify(body),
        headers: {
            "Content-type": "application/json"
        }
    }).then(res => res.json()).then(data => {
        console.log(data);
        if (data.status === 200)
            window.location.href = data.redirect_url;
        else
            showBookingAlert(data.message || "Đặt phòng không thành công!");
    }).catch(err => {
        console.error(err);
        showBookingAlert("Lỗi kết nối server!");
    });
}
