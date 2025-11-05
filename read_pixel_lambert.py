import rasterio
from rasterio.windows import Window
import pyproj # Thư viện để chuyển đổi CRS

# ==========================================================
# PHẦN BẠN CẦN CHỈNH SỬA
# ==========================================================

# 1. Tên file TIF (cùng thư mục)
filepath = 'soil_clay_output.tif' 

# 2. Tọa độ GỐC của bạn (từ file Excel/CSV)
x_original, y_original = 641374, 7106309

# 3. HỆ QUY CHIẾU GỐC CỦA BẠN (SOURCE CRS)
# Dựa trên nguồn dữ liệu tiếng Pháp, đây RẤT CÓ KHẢ NĂNG là Lambert-93
SOURCE_CRS = 'EPSG:2154' 

# ==========================================================

print(f"Bắt đầu xử lý file: {filepath}")
print(f"Tọa độ gốc: X={x_original}, Y={y_original} (CRS: {SOURCE_CRS})")

try:
    with rasterio.open(filepath) as src:
        
        # CRS của file TIF là 'EPSG:3857'
        TARGET_CRS = src.crs
        print(f"Hệ quy chiếu của file TIF (TARGET CRS): {TARGET_CRS}")

        # 1. Chuyển đổi tọa độ từ Lambert-93 (2154) sang Web Mercator (3857)
        transformer = pyproj.Transformer.from_crs(SOURCE_CRS, TARGET_CRS, always_xy=True)
        x_transformed, y_transformed = transformer.transform(x_original, y_original)

        # === THÊM DÒNG NÀY ===
        print(f"Giá trị NoData của file là: {src.nodata}") 
        # ======================
        
        print(f"\nĐã chuyển đổi tọa độ sang {TARGET_CRS}:")
        print(f"-> X mới = {x_transformed}")
        print(f"-> Y mới = {y_transformed}")

        # 2. Chuyển đổi tọa độ (đã chuyển đổi) sang pixel
        row, col = src.index(x_transformed, y_transformed)
        
        # Lần này, "Hàng" và "Cột" PHẢI là số dương
        print(f"-> Tọa độ pixel tương ứng: (Hàng={row}, Cột={col})")

        # 3. Đọc dữ liệu tại pixel đó
        pixel_window = Window(col, row, 1, 1)
        pixel_value = src.read(window=pixel_window)

        print("\n--- KẾT QUẢ ---")
        print(f"Giá trị pixel tại điểm đó (cho {src.count} band):")
        
        for i, value in enumerate(pixel_value.flatten()):
            print(f"  Band {i+1}: {value}")

except pyproj.exceptions.ProjError as e:
    print(f"\nLỖI CHUYỂN ĐỔI CRS: {e}")
    print(f"-> 'SOURCE_CRS' ('{SOURCE_CRS}') có thể không đúng.")
except IndexError:
    print(f"\nLỖI: Tọa độ (sau khi chuyển đổi) vẫn nằm ngoài phạm vi của file.")
    print("-> Vị trí này không nằm trong file TIF của bạn.")
except Exception as e:
    print(f"\nĐã xảy ra lỗi: {e}")

print("\nĐã chạy xong script.")