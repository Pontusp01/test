import sys
import json


def export_pricelist_acedeb():
    print('ACE Deb pricelist')
    cols = ['tariff', 'manual', 'fixed', 'start', 'min', 'max', 'time', 'diff_tariff', 'presystem']
    s = ""
    for k in cols:
        s += f"{k:>15}"
    print(s)
    print("-" * len(cols) * 15)
    cols.remove('tariff')

    f = open('conf/acedeb.json')
    config = json.load(f)

    tariff_dict = config['PriceLists'][0]['TariffClass']

    for k, v in tariff_dict.items():
        s = ""
        s += f"{k:>15}"
        for c in cols:
            vv = v[c]
            s += f"{vv:>15}"

        print(s)


if __name__ == '__main__':
    globals()[sys.argv[1]]()
