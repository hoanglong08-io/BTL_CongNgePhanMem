function addOrder(btn, madat, madv) {
    let form = btn.closest("form");
    let soLuong = parseInt(form.querySelector('input[name="soluong"]').value) || 1;

    fetch(`/api/orders/${madat}/items/${encodeURIComponent(madv)}/add`, {
        method: "post",
        body: JSON.stringify({
            "so_luong": soLuong
        }),
        headers: {
            "Content-type": "application/json"
        }
    }).then(res => res.json()).then(data => {
        console.log(data);
        if (data.status === 200)
            location.reload();
        else
            alert(data.message || data.mesage || "ERROR");
    });
}

function removeOrder(madat, madv) {
   
        fetch(`/api/orders/${madat}/items/${encodeURIComponent(madv)}/remove`, {
            method: "delete"
        }).then(res => res.json()).then(data => {
            console.log(data);
            if (data.status === 200)
                location.reload();
            else
                alert(data.message || data.mesage || "ERROR");
        });
}
