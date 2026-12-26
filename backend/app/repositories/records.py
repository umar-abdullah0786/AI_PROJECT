from sqlalchemy import select
def rows(db,model,*filters,limit=200,offset=0,order=None):
    q=select(model).where(*filters)
    if order is not None:q=q.order_by(order)
    return list(db.scalars(q.offset(offset).limit(limit)).all())
def record(obj,exclude=()):
    # Explicitly used only for scoped records; never serialize User/Session.
    return {c.name:getattr(obj,c.key) for c in obj.__table__.columns if c.name not in exclude}
def records(objs,exclude=()):return [record(o,exclude) for o in objs]
