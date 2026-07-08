from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session

DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/ecommerce_db"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)
Base = declarative_base()

# ORM Model
class ProductModel(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    price = Column(Float, nullable=False)

# Pydantic Schema cho dữ liệu gửi lên từ Client
class ProductUpdate(BaseModel):
    name: str
    price: float

app = FastAPI()

# 5.1. Tạo hàm Dependency để quản lý Session an toàn
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close() # Đảm bảo session luôn được đóng sau khi request xử lý xong

# 5.2. Sửa API cập nhật sản phẩm
@app.put("/products/{product_id}")
def update_product(
    product_id: int, 
    product_update: ProductUpdate, 
    db: Session = Depends(get_db) # Inject database session vào đây
):
    # 1. Tìm sản phẩm trong database theo id
    product = db.query(ProductModel).filter(
        ProductModel.id == product_id
    ).first()

    # 2. Quy tắc hệ thống: Nếu không tồn tại, trả về lỗi 404 Not Found đúng chuẩn FastAPI
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )

    # 3. Cập nhật dữ liệu mới vào bản ghi cũ
    product.name = product_update.name
    product.price = product_update.price

    # 4. Gọi commit() để lưu thay đổi thực sự vào MySQL
    db.commit()

    # 5. Gọi refresh() để nạp lại dữ liệu mới nhất từ database vào object python
    db.refresh(product)

    # 6. Trả về thông tin sản phẩm sau khi cập nhật thành công
    return {
        "message": "Product updated successfully",
        "data": {
            "id": product.id,
            "name": product.name,
            "price": product.price
        }
    }