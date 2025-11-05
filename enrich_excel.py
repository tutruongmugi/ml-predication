import pandas as pd
import rasterio
import pyproj
from rasterio.windows import Window
import time

# ==========================================================
# PHẦN BẠN CẦN CHỈNH SỬA
# ==========================================================

# 1. Tên file Excel/CSV đầu vào
# Dựa trên ảnh của bạn, nó có vẻ là file CSV (dù bạn gọi là Excel)
# Nếu là file CSV, hãy dùng tên file .csv
INPUT_FILE = 'swi.9750-9999.csv' 

# 2. Tên file TIF chứa dữ liệu clay
TIF_FILE = 'soil_clay_output.tif'

# 3. Tên file Excel kết quả sẽ xuất ra
OUTPUT_FILE = 'swi.9750-9999_enrich_soil_clay.xlsx'

# 4. Thông tin Hệ quy chiếu (CRS)
SOURCE_CRS = 'EPSG:2154' # Lambert-93 (từ dữ liệu Pháp)
# (CRS của file TIF sẽ được tự động đọc)

# ==========================================================

def get_pixel_value(tif_reader, x_original, y_original, transformer):
    """
    Hàm này lấy giá trị pixel từ tọa độ gốc, 
    bao gồm cả việc chuyển đổi CRS.
    """
    try:
        # 1. Chuyển đổi tọa độ
        x_transformed, y_transformed = transformer.transform(x_original, y_original)
        
        # 2. Tìm pixel
        row, col = tif_reader.index(x_transformed, y_transformed)
        
        # 3. Đọc dữ liệu
        pixel_window = Window(col, row, 1, 1)
        pixel_value = tif_reader.read(window=pixel_window)
        
        # Lấy giá trị của band 1 và trả về
        return pixel_value.flatten()[0]

    except IndexError:
        # Nếu điểm nằm ngoài phạm vi file TIF, trả về None
        return None
    except Exception as e:
        print(f"Lỗi khi xử lý ({x_original}, {y_original}): {e}")
        return None

def main():
    print(f"Bắt đầu quá trình enrichment...")
    start_time = time.time()

    # --- Bước 1: Đọc file Excel/CSV ---
    # Dựa trên ảnh của bạn, file này dùng dấu chấm phẩy (;) làm phân cách
    print(f"Đang đọc file đầu vào: {INPUT_FILE}")
    try:
        # Thử đọc file CSV với dấu chấm phẩy
        df = pd.read_csv(INPUT_FILE, sep=';')
    except Exception as e:
        print(f"Lỗi khi đọc file: {e}")
        print("Đang thử đọc file Excel (.xlsx)...")
        try:
            df = pd.read_excel(INPUT_FILE)
        except Exception as e2:
            print(f"Lỗi khi đọc file Excel: {e2}")
            print("Vui lòng kiểm tra lại tên file và định dạng (CSV hoặc Excel).")
            return

    print(f"Đã đọc thành công {len(df)} dòng.")
    
    # Lấy tên cột X, Y từ ảnh của bạn
    # Hãy đảm bảo tên cột "LAMBX" và "LAMBY" là chính xác
    col_x = 'LAMBX'
    col_y = 'LAMBY'
    
    # Kiểm tra xem cột có tồn tại không
    if col_x not in df.columns or col_y not in df.columns:
        print(f"LỖI: Không tìm thấy cột {col_x} hoặc {col_y} trong file.")
        print(f"Các cột tìm thấy là: {df.columns.tolist()}")
        print("Lưu ý: Tên cột có thể bao gồm cả dấu ngoặc kép.")
        return

    # --- Bước 2: Mở file TIF và chuẩn bị CRS ---
    print(f"Đang mở file TIF: {TIF_FILE}")
    with rasterio.open(TIF_FILE) as src:
        
        TARGET_CRS = src.crs
        print(f"File TIF CRS (Target): {TARGET_CRS}")
        print(f"Dữ liệu nguồn CRS (Source): {SOURCE_CRS}")
        
        # Tạo đối tượng transformer để tái sử dụng
        transformer = pyproj.Transformer.from_crs(SOURCE_CRS, TARGET_CRS, always_xy=True)
        
        # Lấy giá trị NoData
        nodata_value = src.nodata
        print(f"Giá trị NoData của TIF là: {nodata_value}")

        # --- Bước 3: Lặp qua từng dòng và lấy dữ liệu ---
        print("Bắt đầu lấy dữ liệu clay cho từng dòng (có thể mất vài phút)...")
        
        # df.apply() là cách nhanh để lặp qua các dòng
        # Nó sẽ gọi hàm get_pixel_value cho mỗi dòng
        new_column = df.apply(
            lambda row: get_pixel_value(src, row[col_x], row[col_y], transformer),
            axis=1 # axis=1 nghĩa là áp dụng theo hàng
        )
        
        # Gán kết quả vào một cột mới tên là 'soil_clay'
        df['soil_clay'] = new_column
        
        # Thay thế các giá trị NoData bằng NaN (Not a Number) để dễ lọc hơn
        if nodata_value is not None:
            df['soil_clay'] = df['soil_clay'].replace(nodata_value, pd.NA)

    # --- Bước 4: Lưu kết quả ra file Excel mới ---
    print(f"\nHoàn thành enrichment. Đang lưu kết quả vào: {OUTPUT_FILE}")
    try:
        df.to_excel(OUTPUT_FILE, index=False)
    except Exception as e:
        print(f"Lỗi khi lưu file Excel: {e}")
        return

    end_time = time.time()
    print("\n--- HOÀN TẤT ---")
    print(f"Đã xử lý {len(df)} dòng.")
    print(f"File kết quả đã được lưu tại: {OUTPUT_FILE}")
    print(f"Tổng thời gian: {end_time - start_time:.2f} giây.")

# Chạy hàm main khi script được thực thi
if __name__ == "__main__":
    main()