import math


def montar_pagina(itens, total, page, per_page):
    return {
        "data": itens,
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": math.ceil(total / per_page) if total else 0
        }
    }
