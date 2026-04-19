"""Check all columns in Excel to find English LL names."""
import openpyxl

EXCEL = r'c:\Users\Man In Black\Downloads\folder\RSP_Constituency_Census_Data 22_Local Level Mapping.xlsx'
wb = openpyxl.load_workbook(EXCEL, read_only=True, data_only=True)
ws = wb['Sheet1']

# Get all column headers (row 1)
headers = []
for cell in ws[1]:
    headers.append((cell.column, cell.value))
print("All columns:")
for col, val in headers:
    print(f"  Col {col}: {val}")

# Show rows 2-4 with ALL columns
print("\nRow 2-4 full data:")
for row_idx in range(2, 5):
    row = ws[row_idx]
    print(f"\n  Row {row_idx}:")
    for cell in row:
        if cell.value is not None:
            print(f"    Col {cell.column} ({headers[cell.column-1][1]}): {cell.value}")
