import requests

def send_telegram_alert(bot_token, chat_id, photo_url, caption=""):
    url = f"https://api.telegram.org/bot{bot_token}/sendPhoto?chat_id={chat_id}"
    params = {"caption": caption}
    img=open(photo_url, 'rb')
    response = requests.post(url,files={'photo': img}, params=params)
    img.close()
    if response.status_code == 200:
        print("Alert sent successfully!")
    else:
        print(f"Failed to send Alert. Status code: {response.status_code}")