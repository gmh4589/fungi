import json
import locale
import os


class Locale:

    def __init__(self):
        super().__init__()

        def create_setting_json():
            lang = locale.getdefaultlocale()[0].split('_')[0]
            setting = {}
            setting['lang'] = lang

            with open('setting.json', 'w', encoding='utf-8') as fp:
                json.dump(setting, fp, indent=4)

            return setting['lang']

        if not os.path.exists('setting.json'):
            lang = create_setting_json()

        else:

            try:
                with open('setting.json', 'r', encoding='utf-8') as json_file:
                    setting = json.load(json_file)

                lang = setting['lang']
            except json.JSONDecodeError:
                lang = create_setting_json()

        json_path = f'data/local/{lang}.json'
        
        if not os.path.exists(json_path):
            json_path = f'data/local/en.json'

        with open(json_path, 'r', encoding='utf-8') as json_file:
            self.local = json.load(json_file)
