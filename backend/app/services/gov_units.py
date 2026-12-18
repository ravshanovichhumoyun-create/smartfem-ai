"""Davlat panellarida jadval qatorlari: hudud filtri bo'yicha viloyatlar yoki tumanlar, ko'rsatkichlar yig'indisi."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import District, Region
from app.services.scope import Scope


class Units:
    """Jadval qatorlari: filtrsiz bo'lsa — viloyatlar, aks holda — tumanlar. Tuman ko'rsatkichlari yig'iladi."""

    def __init__(self, db: Session, scope: Scope):
        self.districts = {d.id: d for d in db.scalars(select(District).where(District.id.in_(scope.district_ids))
                                                      .order_by(District.name))}
        regions = {r.id: r for r in db.scalars(select(Region))}
        self.by_region = scope.level == "region"
        if self.by_region:
            ids = sorted({d.region_id for d in self.districts.values()}, key=lambda i: regions[i].name)
            self.rows = [{"id": i, "name": regions[i].name, "kind": "region", "region": None} for i in ids]
        else:
            self.rows = [{"id": d.id, "name": d.name, "kind": "district", "region": regions[d.region_id].name}
                         for d in self.districts.values()]
        self.region_names = {r.id: r.name for r in regions.values()}

    def key(self, district_id: int) -> int:
        """Tuman qaysi qatorga kiradi."""
        return self.districts[district_id].region_id if self.by_region else district_id

    def table(self, per_district: dict[int, dict], keys: tuple[str, ...]) -> list[dict]:
        """per_district: {tuman_id: {kalit: son}} -> qatorlar (har kalit bo'yicha yig'indi, yo'qlari 0)."""
        out = {r["id"]: {**r, **dict.fromkeys(keys, 0)} for r in self.rows}
        for district_id, values in per_district.items():
            if district_id in self.districts:
                row = out[self.key(district_id)]
                for k in keys:
                    row[k] += values.get(k) or 0
        return list(out.values())
