# NIC Code Research

## Source
National Industrial Classification (NIC) 2008, Ministry of Statistics and Programme Implementation, Government of India.

## NIC Structure
- 2-digit: Division (broad category)
- 4-digit: Group
- 5-digit: Class/line of activity

## Common NIC Codes for MSME Services

| Code | Description | Division | Group |
|------|-------------|----------|-------|
| 62011 | Computer programming activities | 62 | 6201 |
| 62013 | Computer consultancy activities | 62 | 6201 |
| 62099 | Other information technology and computer service activities | 62 | 6209 |
| 63111 | Data processing and web hosting activities | 63 | 6311 |
| 63121 | Web portals | 63 | 6312 |
| 74103 | Graphic design | 74 | 7410 |
| 74104 | Interior design | 74 | 7410 |
| 85499 | Other educational services n.e.c. | 85 | 8549 |

## Common NIC Codes for MSME Manufacturing

| Code | Description | Division | Group |
|------|-------------|----------|-------|
| 13131 | Finishing of textiles | 13 | 1313 |
| 14101 | Manufacturing of garments | 14 | 1410 |
| 16219 | Manufacturing of wood products n.e.c. | 16 | 1621 |
| 17091 | Manufacturing of paper products n.e.c. | 17 | 1709 |
| 20291 | Manufacturing of soap and detergents | 20 | 2029 |
| 25991 | Manufacturing of metal products n.e.c. | 25 | 2599 |

## Common NIC Codes for Trading

| Code | Description | Division |
|------|-------------|----------|
| 45201 | Wholesale of machinery and equipment | 45 |
| 46499 | Wholesale of other goods n.e.c. | 46 |
| 47111 | Retail sale in non-specialised stores | 47 |

> Note: Trading codes (45, 46, 47) may limit MSME benefits. Select only if actually trading.

## NIC Selection Guidelines (from portal)
1. Select 2-digit division first
2. Then 4-digit group
3. Then 5-digit class
4. Or use "Search NIC Code" word search
5. Click "Add Activity" after each code
6. Multiple activities can be added to one registration

## How the System Maps NIC

The AI NIC mapper:
1. Reads the business activity description
2. Suggests appropriate NIC codes with confidence scores
3. Distinguishes primary from additional activities
4. Flags uncertain classifications for manual confirmation
5. Never invents NIC codes
6. Never selects an uncertain code without confirmation

## Uncertain Classifications
If the AI is uncertain about a NIC code, it sets `needs_confirmation: true` and the user must manually verify the code on the portal before proceeding.
