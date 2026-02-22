"""
Generador de tarjetas de crédito con validación Luhn.
"""
import re
from datetime import datetime
from random import randint
from typing import List, Tuple


class Generator:
    def __init__(self, bin_str: str, quantity: int = 10, return_list: bool = False) -> None:
        self.data = self.get_info(bin_str)
        self.quantity = quantity
        self.return_list = return_list

    def generate_ccs(self) -> str | List[str]:
        ccs = []
        cc, mes, year, cvv = self.data
        current_year = datetime.now().year
        for _ in range(self.quantity):
            ccg = self.gen_cc(cc)
            anog = self.gen_year(year)
            current_month_flag = int(anog) == current_year
            mesg = self.gen_mes(mes, current_month=current_month_flag)
            cvvg = self.generate_cvv(ccg)
            ccf = f"{ccg}|{mesg}|{anog}|{cvvg}"
            ccs.append(ccf)
        return ccs if self.return_list else "\n".join(ccs)

    @staticmethod
    def gen_cc(cc: str) -> str:
        while True:
            cc_final = ""
            target_len = 15 if cc.startswith("3") else 16
            filled_cc = cc.ljust(target_len, "x")
            for d in filled_cc:
                if d.isdigit():
                    cc_final += d
                else:
                    cc_final += str(randint(0, 9))
            if Generator.is_luhn_valid(cc_final):
                return cc_final

    @staticmethod
    def gen_mes(mes: str = "x", current_month: bool = False) -> str:
        if mes.isdigit() and 1 <= int(mes) <= 12:
            return mes.zfill(2)
        range_start = datetime.now().month if current_month else 1
        return str(randint(range_start, 12)).zfill(2)

    @staticmethod
    def gen_year(year: str = "x") -> str:
        if year.isdigit():
            return year
        current_year = datetime.now().year
        return str(randint(current_year, current_year + 10))

    @staticmethod
    def get_info(bin_str: str) -> Tuple[str, str, str, str]:
        raw_parts = re.split(r"[|/:\s]+", bin_str.strip())
        parts = [p for p in raw_parts if p]
        cc = parts[0] if parts else "400000xxxxxxxxxx"
        mes = parts[1] if len(parts) > 1 else "rnd"
        year = parts[2] if len(parts) > 2 else "rnd"
        cvv = parts[3] if len(parts) > 3 else "rnd"
        if len(year) == 2 and year.isdigit():
            year = "20" + year
        return cc, mes, year, cvv

    @staticmethod
    def generate_cvv(cc: str) -> str:
        if cc.startswith("3"):
            return str(randint(1000, 9999))
        return str(randint(100, 999))

    @staticmethod
    def is_luhn_valid(cc: str) -> bool:
        num = list(map(int, str(cc)))
        return sum(num[::-2] + [sum(divmod(d * 2, 10)) for d in num[-2::-2]]) % 10 == 0
