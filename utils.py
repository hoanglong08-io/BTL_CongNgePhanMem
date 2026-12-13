from datetime import datetime, date, timedelta
from decimal import Decimal

current_day = date.today() 
current_datetime = datetime.now()

datetime_f="%Y-%m-%d %H:%M"

#ép kieu time
def parse_time(time_str):
    try:
        return datetime.strptime(time_str, "%H:%M").time()
    except ValueError:
        return None

def parse_datetime(dt):
    return datetime.strftime(dt, datetime_f)

def date_time_concate(time_str):
    full_datetime=f"{current_day} {time_str}"
    print(full_datetime)
    try:
        return datetime.strptime(full_datetime, datetime_f)
    except ValueError:
        return None

def get_duration_hour(start, end):
    if type(start) == str:
        start=date_time_concate(start)
    if type(end) == str:
        end=date_time_concate(end)
    total_second = (end-start).total_seconds()
    hours=total_second//3600
    remainin=total_second%3600
    #loos 10 phut se thanh 1 tieng
    if remainin >= 600:
            hours+=1
    return hours


def tinh_tien_phong(start, end, price):
    hours = get_duration_hour(start=start, end=end)
    hours_dec = Decimal(str(hours))
    price_dec = Decimal(str(price))

    total_price = hours_dec * price_dec
    return hours, total_price


def dau_thang(moc):
    return moc.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

def dau_thang_sau(moc):
    return (dau_thang(moc) + timedelta(days=32)).replace(day=1)