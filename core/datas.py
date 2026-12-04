from datetime import timedelta


def semana(ref):
    seg = ref - timedelta(days=ref.weekday())
    return seg, seg + timedelta(days=6), seg - timedelta(days=7), seg + timedelta(days=7)
