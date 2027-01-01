const baseline = {
  "revision": "98160007e6ff849e176addff0df504e497218430",
  "releaseSHA256": "6a7a0de32a553d7ba4171b603ae1685e218f549a7b122ee99a63d0965739f5a5",
  "date": "2027-01-01",
  "cadPerUSD": 1.4,
  "groups": {
    "frame": {
      "name": "Keel and structural supports",
      "cost": [
        [
          "Hardware, shims, screws and nuts",
          9,
          "Allowance",
          "",
          0,
          "Hardware, shims, screws and nuts"
        ],
        [
          "Bonding, films and thermal supplies used",
          2,
          "Allowance",
          "",
          0,
          "Bonding, films and thermal supplies used"
        ],
        [
          "G10 cuts, sheet stock, machining and spacers",
          66,
          "Allowance",
          "",
          0,
          "G10 cuts, sheet stock, machining and spacers"
        ]
      ],
      "weight": [
        [
          "Keel Y01 alone",
          89.7462,
          "CAD estimate",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/cad/Y01.step"
        ],
        [
          "G10 stiffener and seats, posts and fork supports",
          24.1718,
          "CAD estimate",
          ""
        ],
        [
          "Shared fasteners including the remaining M3 screws",
          34.1776,
          "CAD estimate",
          ""
        ],
        [
          "Other spacers, shims and bonds",
          3.0,
          "Allowance",
          ""
        ]
      ],
      "description": "The 264 × 93 × 3 mm G10 keel carries the motor seats, supports and removable pack. The center opening allows underside service. The 85 × 77 mm hatch reduces modeled deflection under 10 N from 0.383 to 0.144 mm.",
      "sources": {
        "Keel STEP": "cad/Y01.step",
        "Plate study": "studio/hatch.json",
        "Structural CAD": "cad/",
        "Custom parts": "studio/make.csv"
      }
    },
    "batt": {
      "name": "Battery, hatch and gate",
      "cost": [
        [
          "Y22 / Protected 3S1P pack 3s1pmj1",
          37.786,
          "Catalogue",
          "https://liionwholesale.com/products/3s1p-3-7v-3500mah-18650-battery-with-wires-and-connector-lg-mj1-cell-inside",
          0,
          "Y22 / Protected 3S1P pack 3s1pmj1"
        ],
        [
          "12 x Y17 / Y18 hardware",
          1.14,
          "Project",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/Battery.md",
          0,
          "Y17 / Y18 hardware"
        ],
        [
          "Hardware, shims, screws and nuts",
          1,
          "Allowance",
          "",
          0,
          "Hardware, shims, screws and nuts"
        ],
        [
          "G10 cuts, sheet stock, machining and spacers",
          21,
          "Allowance",
          "",
          0,
          "G10 cuts, sheet stock, machining and spacers"
        ],
        [
          "Printed parts, pads and other custom parts",
          10,
          "Allowance",
          "",
          0,
          "Printed parts, pads and other custom parts"
        ]
      ],
      "weight": [
        [
          "Three MJ1 cells at 49 g",
          147.0,
          "Cell data",
          "https://www.simpower.co.nz/wp-content/uploads/2026/11/EBMJ11865-datasheet.pdf#page=4"
        ],
        [
          "Pack wrap, protection, tabs and pigtails",
          14.0,
          "Allowance",
          ""
        ],
        [
          "G10 hatch Y11",
          32.4931,
          "CAD estimate",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/studio/hatch.json"
        ],
        [
          "Printed Y12 and foam pads",
          29.8123,
          "CAD estimate",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/Battery.md"
        ],
        [
          "Eight M3 screws and eight captive locknuts",
          12.5746,
          "CAD estimate",
          ""
        ]
      ],
      "description": "Y22 is a sealed Liion Wholesale 3s1pmj1 pack with an XT30 disconnect. Four M3 × 12 screws release the 3 mm G10 hatch. The printed Y12 frame retains eight locknuts and two 49 mm crown pads. Four M3 × 8 screws stay fixed.",
      "sources": {
        "Pack and bay": "Battery.md",
        "Bay STEP": "Y22.step",
        "Hatch": "cad/Y11.step",
        "Gate STL": "cad/Y12.stl",
        "Installation": "Y22.mp4",
        "Motion data": "studio/battery-service.json"
      }
    },
    "wheel": {
      "name": "Four P60 mecanum wheels",
      "cost": [
        [
          "P60 parts and materials incl. magnets",
          77.1992,
          "Project",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/print-wheel/shopping.csv",
          113.5768,
          "Wheel sets with magnets and adhesives"
        ]
      ],
      "weight": [
        [
          "Four P60 wheels including magnets",
          249.3851,
          "CAD estimate",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/print-wheel/budget.json"
        ]
      ],
      "description": "Four 60 mm P60 wheels use mirrored black turbine faces and printed rims. Each holds nine silicone rollers with smooth 2 × 30 mm steel pins and two bushings per roller. The 18 mm hex transmits torque. Screw heads sit 1 mm below the face. Unloaded tread clearance has a 1.21 mm lower bound in the model.",
      "sources": {
        "Print guide": "print-wheel/README.md",
        "FL + RR": "print-wheel/P60-FL-RR.step",
        "FR + RL": "print-wheel/P60-FR-RL.step",
        "Print files": "print-wheel/parts/",
        "Fit check": "print-wheel/spin.json",
        "Drop study": "studio/p60-impact.csv"
      }
    },
    "drive": {
      "name": "Motors, mounts and feedback",
      "cost": [
        [
          "4 x HA-U / TMAG5273A1QDBVR",
          6.32,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/texas-instruments/TMAG5273A1QDBVR/15666785",
          0,
          "HA-U / TMAG5273A1QDBVR"
        ],
        [
          "4 x B01 / Metal shaft TT with quadrature 4195",
          60,
          "Catalogue",
          "https://leeselectronic.com/en/product/4195-tt-motor-3-6vdc-metal-gearbox-w-quadrature-encoder.html",
          0,
          "B01 / Metal shaft TT with quadrature 4195"
        ],
        [
          "2 x B09 / Dual H-bridge 2130",
          30.66,
          "Catalogue",
          "https://www.pololu.com/product/2130",
          0,
          "B09 / Dual H-bridge 2130"
        ],
        [
          "Axle bare boards",
          5.2332,
          "PCB lot / 5",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/lots.csv",
          20.9328,
          "Bare PCB sets / one fifth of US$360.90"
        ],
        [
          "Hub bare boards",
          8.6492,
          "PCB lot / 5",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/lots.csv",
          34.5968,
          "Bare PCB sets / one fifth of US$360.90"
        ],
        [
          "Hardware, shims, screws and nuts",
          12,
          "Allowance",
          "",
          0,
          "Hardware, shims, screws and nuts"
        ],
        [
          "G10 cuts, sheet stock, machining and spacers",
          6,
          "Allowance",
          "",
          0,
          "G10 cuts, sheet stock, machining and spacers"
        ],
        [
          "Printed parts, pads and other custom parts",
          12,
          "Allowance",
          "",
          0,
          "Printed parts, pads and other custom parts"
        ],
        [
          "Remaining ICs, passives, fuses and heat sinks",
          9,
          "Allowance",
          "",
          0,
          "Remaining ICs, passives, fuses and heat sinks"
        ]
      ],
      "weight": [
        [
          "Two AX and four HA boards",
          4.8933,
          "Layer areas",
          "https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/boards"
        ],
        [
          "Four TT motors at 46 g each, using a different ratio as a proxy",
          184.0,
          "Proxy",
          "https://www.laskakit.cz/en/tt-motor-s-celokovovou-prevodovkou-9v-1-90--ab1-enkoder/"
        ],
        [
          "Four printed mounts and G10 seats",
          57.4007,
          "CAD estimate",
          ""
        ],
        [
          "Cross bolts, mount nuts and 16 lower M3 screws",
          30.6675,
          "CAD estimate",
          ""
        ],
        [
          "Two assembled DRV8833 carriers",
          2.0,
          "Listed",
          "https://www.pololu.com/product/2130/specs"
        ],
        [
          "Hall and decoder components and solder",
          2.2,
          "Allowance",
          ""
        ]
      ],
      "description": "Four Lee’s 4195 gearmotors drive through two Pololu 2130 dual bridges. Each ATtiny1616 axle reader compares rotor quadrature with two TMAG5273A1 pickups and 9042 hub magnets. The controller assumes 576 rotor edges per output turn and measures 64 hub sectors. Verify the gear ratio, phase levels and lash on actual motors.",
      "sources": {
        "Motor": "Motor.md",
        "Station CAD": "cad/FL-Station.step",
        "Hub": "Hub.md",
        "Axle code": "firmware/axle.cpp",
        "Backlash logic": "firmware/dual.h",
        "Drive trials": "checks/drive.csv"
      }
    },
    "arms": {
      "name": "Gripper, pan servo and servo board",
      "cost": [
        [
          "AA-U1 / PCA9685PW,118",
          6.16,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/nxp-usa-inc/PCA9685PW-118/2034325?s=N4Ig7CBcoIYE5QIwA5EGYA0IYBcmZAAcBLKATgDYAWFKgXzqA",
          0,
          "AA-U1 / PCA9685PW,118"
        ],
        [
          "AA-Y1 / ASFL1-24.576MHZ-EC-T",
          3.17,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/abracon-llc/ASFL1-24-576MHZ-EC-T/687864",
          0,
          "AA-Y1 / ASFL1-24.576MHZ-EC-T"
        ],
        [
          "AA-U4 / SN74LVC1G74DCTR",
          1.23,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/texas-instruments/SN74LVC1G74DCTR/2195378",
          0,
          "AA-U4 / SN74LVC1G74DCTR"
        ],
        [
          "AA-U7 / TPS22990DMLR",
          1.88,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/texas-instruments/TPS22990DMLR/6148959",
          0,
          "AA-U7 / TPS22990DMLR"
        ],
        [
          "AA-U8 / SN74LVC3G06DCUR",
          0.81,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/texas-instruments/SN74LVC3G06DCUR/484470",
          0,
          "AA-U8 / SN74LVC3G06DCUR"
        ],
        [
          "AA-U15 / SN74LVC1G74DCTR",
          1.23,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/texas-instruments/SN74LVC1G74DCTR/2195378",
          0,
          "AA-U15 / SN74LVC1G74DCTR"
        ],
        [
          "AA-U17 / TLV809K33DBZR",
          1.03,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/texas-instruments/TLV809K33DBZR/5224464",
          0,
          "AA-U17 / TLV809K33DBZR"
        ],
        [
          "AA-U9 / AQY412S",
          8.17,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/panasonic-electric-works/AQY412S/2125662",
          0,
          "AA-U9 / AQY412S"
        ],
        [
          "AA-U10 / AQY412S",
          8.17,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/panasonic-electric-works/AQY412S/2125662",
          0,
          "AA-U10 / AQY412S"
        ],
        [
          "AA-U11 / AQY412S",
          8.17,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/panasonic-electric-works/AQY412S/2125662",
          0,
          "AA-U11 / AQY412S"
        ],
        [
          "3 x AK-R / RCER71E226MWK1H03B",
          6.81,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/murata-electronics/RCER71E226MWK1H03B/4277777",
          0,
          "AK-R / RCER71E226MWK1H03B"
        ],
        [
          "3 x B05 / Metal gear servo 1143",
          41.79,
          "Catalogue",
          "https://www.adafruit.com/product/1143",
          0,
          "B05 / Metal gear servo 1143"
        ],
        [
          "AA01 bare boards",
          9.016,
          "PCB lot / 5",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/lots.csv",
          36.064,
          "Bare PCB sets / one fifth of US$360.90"
        ],
        [
          "Hardware, shims, screws and nuts",
          5,
          "Allowance",
          "",
          0,
          "Hardware, shims, screws and nuts"
        ],
        [
          "Bonding, films and thermal supplies used",
          3,
          "Allowance",
          "",
          0,
          "Bonding, films and thermal supplies used"
        ],
        [
          "G10 cuts, sheet stock, machining and spacers",
          17,
          "Allowance",
          "",
          0,
          "G10 cuts, sheet stock, machining and spacers"
        ],
        [
          "Printed parts, pads and other custom parts",
          4,
          "Allowance",
          "",
          0,
          "Printed parts, pads and other custom parts"
        ],
        [
          "Remaining ICs, passives, fuses and heat sinks",
          14,
          "Allowance",
          "",
          0,
          "Remaining ICs, passives, fuses and heat sinks"
        ]
      ],
      "weight": [
        [
          "AA01 board",
          7.1018,
          "Layer areas",
          "https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/boards"
        ],
        [
          "Three MG90D servos",
          40.2,
          "Listed",
          "https://www.adafruit.com/product/1143"
        ],
        [
          "G10 bridge and POM posts",
          26.1552,
          "CAD estimate",
          ""
        ],
        [
          "Jaws, pads, horns, bushings and jaw screws",
          9.9091,
          "CAD estimate",
          ""
        ],
        [
          "Servo electronics, local taps, seals and hardware",
          7.0,
          "Allowance",
          ""
        ]
      ],
      "description": "The AA01 controller plugs directly into AF01 through J1, J2, J3 and J7. A PCA9685 drives three MG90D servos for the two jaws and camera pan. Each sealed tap adds a 22 µF capacitor across the continuous supply and return. Inspect the jaw leads during removal.",
      "sources": {
        "Socket drawing": "Socket.md",
        "Servo taps": "Harness.md",
        "Board": "boards/Edge/",
        "Controller logic": "../src/edge.h",
        "Service order": "Service.md"
      }
    },
    "wire": {
      "name": "Wiring and connectors",
      "cost": [
        [
          "AA-J4 / TSW-103-07-G-S",
          0.4,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/samtec-inc/TSW-103-07-G-S/1101324",
          0,
          "AA-J4 / TSW-103-07-G-S"
        ],
        [
          "AA-J5 / TSW-103-07-G-S",
          0.4,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/samtec-inc/TSW-103-07-G-S/1101324",
          0,
          "AA-J5 / TSW-103-07-G-S"
        ],
        [
          "AA-J6 / TSW-103-07-G-S",
          0.4,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/samtec-inc/TSW-103-07-G-S/1101324",
          0,
          "AA-J6 / TSW-103-07-G-S"
        ],
        [
          "13 x ZHP / ZHR-4",
          2.08,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/jst-sales-america-inc/ZHR-4/608643",
          0,
          "ZHP / ZHR-4"
        ],
        [
          "2 x LOCAL-SLW1 / SLW-101-01-G-S",
          0.92,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/samtec-inc/SLW-101-01-G-S/1104636",
          0,
          "LOCAL-SLW1 / SLW-101-01-G-S"
        ],
        [
          "2 x LOCAL-SLW4 / SLW-104-01-G-S",
          2.58,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/samtec-inc/SLW-104-01-G-S/1104633",
          0,
          "LOCAL-SLW4 / SLW-104-01-G-S"
        ],
        [
          "2 x LOCAL-TSW4 / TSW-104-05-G-S",
          2.32,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/samtec-inc/TSW-104-05-G-S/1100517",
          0,
          "LOCAL-TSW4 / TSW-104-05-G-S"
        ],
        [
          "2 x LOCAL-SLW5 / SLW-105-01-G-S",
          3.12,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/samtec-inc/SLW-105-01-G-S/1104632",
          0,
          "LOCAL-SLW5 / SLW-105-01-G-S"
        ],
        [
          "2 x LOCAL-TSW5 / TSW-105-05-G-S",
          1.84,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/samtec-inc/TSW-105-05-G-S/1100516",
          0,
          "LOCAL-TSW5 / TSW-105-05-G-S"
        ],
        [
          "4 x SLW4 / SLW-104-01-G-S",
          5.16,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/samtec-inc/SLW-104-01-G-S/1104633",
          0,
          "SLW4 / SLW-104-01-G-S"
        ],
        [
          "4 x TSW4 / TSW-104-05-G-S",
          4.64,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/samtec-inc/TSW-104-05-G-S/1100517",
          0,
          "TSW4 / TSW-104-05-G-S"
        ],
        [
          "4 x SLW8 / SLW-108-01-G-S",
          12.28,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/samtec-inc/SLW-108-01-G-S/1104629",
          0,
          "SLW8 / SLW-108-01-G-S"
        ],
        [
          "4 x TSW8 / TSW-108-05-G-S",
          7.68,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/samtec-inc/TSW-108-05-G-S/1100513",
          0,
          "TSW8 / TSW-108-05-G-S"
        ],
        [
          "SLW5 / SLW-105-01-G-S",
          1.56,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/samtec-inc/SLW-105-01-G-S/1104632",
          0,
          "SLW5 / SLW-105-01-G-S"
        ],
        [
          "Wire cut lengths and protection",
          65,
          "Allowance",
          "",
          0,
          "Wire cut lengths and protection"
        ],
        [
          "Bonding, films and thermal supplies used",
          5,
          "Allowance",
          "",
          0,
          "Bonding, films and thermal supplies used"
        ],
        [
          "Plug and socket hardware, contacts and power connectors",
          46,
          "Allowance",
          "",
          0,
          "Plug and socket hardware, contacts and power connectors"
        ]
      ],
      "weight": [
        [
          "Installed wire, excluding RF and supplied servo cables",
          9.7999,
          "Wire geometry",
          ""
        ],
        [
          "Connector bodies, pins, sockets, strain relief and solder",
          38.0,
          "Allowance",
          ""
        ]
      ],
      "description": "AF01 carries fixed paths. Service disconnects stay with the removable modules. The schedule identifies all 175 circuits by net and pin, including 93 flexible leads and 82 rigid contacts. Use the loom lengths and socket list for forming and assembly. Check the 15 bend exceptions before cutting production wire.",
      "sources": {
        "Pin schedule": "connections.csv",
        "Connector map": "ports.svg",
        "Loom": "checks/loom.csv",
        "Sockets": "checks/socket-order.csv",
        "Bends": "checks/bend-review.csv",
        "Service motion": "Motion.md"
      }
    },
    "dc": {
      "name": "Power converters and current monitor",
      "cost": [
        [
          "2 x B28 / EEU-FR1C471B",
          2.34,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/panasonic-electronic-components/EEU-FR1C471B/2504111",
          0,
          "B28 / EEU-FR1C471B"
        ],
        [
          "B72 / INA260AIPWR",
          9.88,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/texas-instruments/INA260AIPWR/8133126",
          0,
          "B72 / INA260AIPWR"
        ],
        [
          "2 x AJ01 / 6SEPC560MW",
          4.36,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/panasonic-industry/6SEPC560MW/4204202",
          0,
          "AJ01 / 6SEPC560MW"
        ],
        [
          "2 x AGB1 / TPSM63606RDLR",
          53.28,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/texas-instruments/TPSM63606RDLR/15856603",
          0,
          "AGB1 / TPSM63606RDLR"
        ],
        [
          "4 x AGB3 / GRM32ER71A476KE15L",
          5.36,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/murata-electronics/GRM32ER71A476KE15L/2039039",
          0,
          "AGB3 / GRM32ER71A476KE15L"
        ],
        [
          "B56 / 5 V motor supply D24V25F5 / 2850",
          36.33,
          "Catalogue",
          "https://www.pololu.com/product/2850",
          0,
          "B56 / 5 V motor supply D24V25F5 / 2850"
        ],
        [
          "AG01 bare boards",
          42.532,
          "PCB lot / 5",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/lots.csv",
          170.128,
          "Bare PCB sets / one fifth of US$360.90"
        ],
        [
          "Monitor bare boards",
          1.4,
          "PCB lot / 5",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/lots.csv",
          5.6,
          "Bare PCB sets / one fifth of US$360.90"
        ],
        [
          "Hardware, shims, screws and nuts",
          1,
          "Allowance",
          "",
          0,
          "Hardware, shims, screws and nuts"
        ],
        [
          "Bonding, films and thermal supplies used",
          4,
          "Allowance",
          "",
          0,
          "Bonding, films and thermal supplies used"
        ],
        [
          "Printed parts, pads and other custom parts",
          2,
          "Allowance",
          "",
          0,
          "Printed parts, pads and other custom parts"
        ],
        [
          "Remaining ICs, passives, fuses and heat sinks",
          8,
          "Allowance",
          "",
          0,
          "Remaining ICs, passives, fuses and heat sinks"
        ]
      ],
      "weight": [
        [
          "Both AG01 and N01 boards",
          3.6783,
          "Layer areas",
          "https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/boards"
        ],
        [
          "Pololu 2850 regulator",
          2.6,
          "Listed",
          "https://www.pololu.com/product/2850/specs"
        ],
        [
          "Converter carrier and monitor mount",
          10.8236,
          "CAD estimate",
          ""
        ],
        [
          "Power modules, passives, fuse, reservoirs and solder",
          10.0,
          "Allowance",
          ""
        ]
      ],
      "description": "N01 measures pack current with an INA260. Two TPSM63606 converters supply the logic and servo rails at nominal 5.02 V and 5.324 V. A Pololu 2850 feeds the 5 V motor rail. Four assumed 0.60 A stalls total 2.40 A against a typical 2.5 A rating. Verify droop and individual bridge currents.",
      "sources": {
        "Converters": "checks/converters.csv",
        "N01 load": "checks/power.json",
        "Pulse heating": "checks/heat.csv",
        "Monitor logic": "../src/monitor.h",
        "Power study": "studio/battery.json"
      }
    },
    "cpu": {
      "name": "Control deck, IMU and radios",
      "cost": [
        [
          "B10 / Controller ESP32-S3-DevKitC-1U-N16R8",
          19.07,
          "Catalogue",
          "https://www.mouser.ca/en/ProductDetail/Espressif-Systems/ESP32-S3-DevKitC-1U-N16R8?qs=sGAEpiMZZMu3sxpa5v1qroz%252BH9M%252BMBcx%2FraNAzohgZQ%3D",
          0,
          "B10 / Controller ESP32-S3-DevKitC-1U-N16R8"
        ],
        [
          "B11 / 2.4 GHz dipole 944",
          11.13,
          "Catalogue",
          "https://www.adafruit.com/product/944",
          0,
          "B11 / 2.4 GHz dipole 944"
        ],
        [
          "B12 / U.FL to RP-SMA 852",
          5.53,
          "Catalogue",
          "https://www.adafruit.com/product/852",
          0,
          "B12 / U.FL to RP-SMA 852"
        ],
        [
          "AV02 / MinIMU-9 v6 2862",
          41.93,
          "Catalogue",
          "https://www.pololu.com/product/2862",
          0,
          "AV02 / MinIMU-9 v6 2862"
        ],
        [
          "Deck bare boards",
          31.4216,
          "PCB lot / 5",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/lots.csv",
          125.6864,
          "Bare PCB sets / one fifth of US$360.90"
        ],
        [
          "BLE and camera",
          12,
          "Allowance",
          "",
          0,
          "BLE and camera"
        ],
        [
          "Hardware, shims, screws and nuts",
          2,
          "Allowance",
          "",
          0,
          "Hardware, shims, screws and nuts"
        ],
        [
          "Printed parts, pads and other custom parts",
          2,
          "Allowance",
          "",
          0,
          "Printed parts, pads and other custom parts"
        ],
        [
          "Remaining ICs, passives, fuses and heat sinks",
          4,
          "Allowance",
          "",
          0,
          "Remaining ICs, passives, fuses and heat sinks"
        ]
      ],
      "weight": [
        [
          "AF01 deck, including copper",
          85.6348,
          "Layer areas",
          "https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/boards"
        ],
        [
          "RF antenna",
          9.92,
          "Listed",
          "https://www.adafruit.com/product/944"
        ],
        [
          "MinIMU-9",
          0.7,
          "Listed",
          "https://www.pololu.com/product/2862/specs"
        ],
        [
          "BLE cassette, IMU support and hardware",
          4.941,
          "CAD estimate",
          ""
        ],
        [
          "DevKit, BLE, coax jumper, deck passives and solder",
          24.0,
          "Allowance",
          ""
        ]
      ],
      "description": "The 285 × 86 mm AF01 deck hosts the ESP32-S3-DevKitC-1U-N16R8, MinIMU-9 v6, BLE module and external antenna path. The compact_4195 firmware reads signed axle reports every 10 ms. Missing, invalid or stale reports inhibit drive.",
      "sources": {
        "Deck": "boards/Deck/",
        "Firmware": "../src/main.cpp",
        "Targets": "../platformio.ini",
        "Frame format": "firmware/frame.h",
        "Native tests": "checks/native.txt"
      }
    },
    "temp": {
      "name": "Temperature monitoring",
      "cost": [
        [
          "2 x Q-1 / ADS7828E/250",
          33.84,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/texas-instruments/ADS7828E-250/417223",
          0,
          "Q-1 / ADS7828E/250"
        ],
        [
          "Q01 bare boards",
          1.4,
          "PCB lot / 5",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/lots.csv",
          5.6,
          "Bare PCB sets / one fifth of US$360.90"
        ],
        [
          "10 x Q-4 / Semitec 223F micro probes",
          252.0,
          "Unquoted",
          "https://bomkey-vip.sell.everychina.com/p-116340046-223fu5183.html",
          0,
          "Q-4 / Semitec 223F micro probes"
        ],
        [
          "Bonding, films and thermal supplies used",
          6,
          "Allowance",
          "",
          0,
          "Bonding, films and thermal supplies used"
        ],
        [
          "Remaining ICs, passives, fuses and heat sinks",
          3,
          "Allowance",
          "",
          0,
          "Remaining ICs, passives, fuses and heat sinks"
        ]
      ],
      "weight": [
        [
          "Q01 laminate, copper and mask",
          1.715,
          "Layer areas",
          "https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/boards"
        ],
        [
          "ADC packages, probe tips, tiles and bonding",
          1.8,
          "Allowance",
          ""
        ]
      ],
      "description": "Two ADS7828 converters on Q01 read ten Semitec 223Fµ5183 probes through five local plugs. The cost estimate assumes US$18 per probe from an unavailable listing. Confirm the quote, bond quality and measured temperatures over the full duty cycle.",
      "sources": {
        "ADC board": "boards/Paired/",
        "Sensor wiring": "Harness.md",
        "Supplier rows": "studio/buy.csv",
        "Test record": "first-article.csv"
      }
    },
    "ctrl": {
      "name": "Rear switches and interlock",
      "cost": [
        [
          "2 x AF10 / 7201SYCQE",
          51.3,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/littelfuse-c-k/7201SYCQE/13634",
          0,
          "AF10 / 7201SYCQE"
        ],
        [
          "Z02 bare boards",
          1.4,
          "PCB lot / 5",
          "https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/lots.csv",
          5.6,
          "Bare PCB sets / one fifth of US$360.90"
        ],
        [
          "Hardware, shims, screws and nuts",
          3,
          "Allowance",
          "",
          0,
          "Hardware, shims, screws and nuts"
        ],
        [
          "Printed parts, pads and other custom parts",
          3,
          "Allowance",
          "",
          0,
          "Printed parts, pads and other custom parts"
        ],
        [
          "Remaining ICs, passives, fuses and heat sinks",
          3,
          "Allowance",
          "",
          0,
          "Remaining ICs, passives, fuses and heat sinks"
        ]
      ],
      "weight": [
        [
          "Z02 board",
          3.1181,
          "Layer areas",
          "https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/boards"
        ],
        [
          "Two C&K 7201SYCQE switches",
          12.88,
          "Listed",
          "https://www.mouser.com/en/ProductDetail/CK/7201SYCQE?qs=V27O%2FkrGudwlxRpSDgio9w%3D%3D"
        ],
        [
          "Printed guard, fasteners and permit posts",
          18.0432,
          "CAD estimate",
          ""
        ],
        [
          "Interlock electronics",
          2.5,
          "Allowance",
          ""
        ]
      ],
      "description": "Two C&K 7201SYCQE switches provide MAIN and CUT at the rear. The Z02 board and socket contacts carry the return and interlock paths. Keep the service order and physical permit checks with the switch assembly.",
      "sources": {
        "Return PCB": "boards/Return/",
        "Bridge cut": "../src/bridge_cut.h",
        "Permit": "../src/pulse_permit.h",
        "Access checks": "checks/access.json"
      }
    },
    "cool": {
      "name": "Blower, tray and heat sinks",
      "cost": [
        [
          "B20 / CBM-5015BF-045-348-20",
          18.22,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/same-sky-formerly-cui-devices/CBM-5015BF-045-348-20/19524664",
          0,
          "B20 / CBM-5015BF-045-348-20"
        ],
        [
          "Hardware, shims, screws and nuts",
          3,
          "Allowance",
          "",
          0,
          "Hardware, shims, screws and nuts"
        ],
        [
          "Bonding, films and thermal supplies used",
          2,
          "Allowance",
          "",
          0,
          "Bonding, films and thermal supplies used"
        ],
        [
          "Printed parts, pads and other custom parts",
          5,
          "Allowance",
          "",
          0,
          "Printed parts, pads and other custom parts"
        ],
        [
          "Remaining ICs, passives, fuses and heat sinks",
          4,
          "Allowance",
          "",
          0,
          "Remaining ICs, passives, fuses and heat sinks"
        ]
      ],
      "weight": [
        [
          "5015 blower",
          28.0,
          "Listed",
          "https://uy.mouser.com/en/ProductDetail/Same-Sky/CBM-5015BF-045-348-20?qs=ulEaXIWI0c8sohErvMjhcw%3D%3D"
        ],
        [
          "Tray, outlet, sinks, columns and fan hardware",
          37.4036,
          "CAD estimate",
          ""
        ]
      ],
      "description": "The CBM-5015BF-045-348-20 blower, tray and heat sinks serve the converter area. The cost includes tray material and hardware. Thermal supplies shared with sensors and other groups are allocated by use. Verify temperatures with the installed tray and fan.",
      "sources": {
        "Tray STEP": "cad/CoolingTray.step",
        "Placement": "cad/CoolingPositions.step",
        "Fan logic": "../src/cooling.h",
        "Hardware": "studio/buy.csv"
      }
    },
    "cam": {
      "name": "Camera and sonar",
      "cost": [
        [
          "B41 / SN74AHCT125N",
          1.48,
          "Catalogue",
          "https://www.digikey.ca/en/products/detail/texas-instruments/SN74AHCT125N/375798?s=N4Ig7CBcoIYE5QIwA5EGYA0IYBcmZAAcBLJANjOWQAYBOMgXwaA",
          0,
          "B41 / SN74AHCT125N"
        ],
        [
          "B15 / Sonar 3942",
          5.53,
          "Catalogue",
          "https://www.adafruit.com/product/3942",
          0,
          "B15 / Sonar 3942"
        ],
        [
          "BLE and camera",
          20,
          "Allowance",
          "",
          0,
          "BLE and camera"
        ],
        [
          "Printed parts, pads and other custom parts",
          2,
          "Allowance",
          "",
          0,
          "Printed parts, pads and other custom parts"
        ]
      ],
      "weight": [
        [
          "Sonar module",
          8.7,
          "Listed",
          "https://www.adafruit.com/product/3942"
        ],
        [
          "ESP32-CAM and camera module, buffer",
          11.0,
          "Allowance",
          ""
        ],
        [
          "Carrier and sonar bracket",
          4.7527,
          "CAD estimate",
          ""
        ]
      ],
      "description": "The ESP32-CAM carries an OV2640 on the pan assembly. An HC-SR04 supplies forward range measurements. The pan servo belongs to the gripper and servo budget. Check the camera lead sweep and sonar echo behavior on the assembled unit.",
      "sources": {
        "Camera mount": "../fabrication/compact/Camera.md",
        "Camera firmware": "../src/b14/main.cpp",
        "Sonar logic": "../src/sonar.h",
        "Installed model": "studio/af-model.json"
      }
    }
  },
  "simulation": {
    "Lumped chassis": 1452.684,
    "Wheels, shafts and rollers": 249.38505373573753,
    "Battery adjustment": 60.0,
    "Mount adjustments": 48.0,
    "Rear controls": 60.0
  },
  "boards": [
    {
      "id": "AF01",
      "name": "Deck",
      "role": "Control deck",
      "count": 1,
      "layers": 4,
      "size": "285x86",
      "lot": "Deck"
    },
    {
      "id": "AG01",
      "name": "AG01",
      "role": "Logic and servo",
      "count": 2,
      "layers": 4,
      "size": "20.32x17.78",
      "lot": "AG01"
    },
    {
      "id": "AA01",
      "name": "Edge",
      "role": "Servo control",
      "count": 1,
      "layers": 4,
      "size": "33.5x69.115",
      "lot": "AA01"
    },
    {
      "id": "N01",
      "name": "Monitor",
      "role": "Pack monitor",
      "count": 1,
      "layers": 2,
      "size": "20x20",
      "lot": "Monitor"
    },
    {
      "id": "Q01",
      "name": "Paired",
      "role": "Temperature",
      "count": 1,
      "layers": 2,
      "size": "33.5x17",
      "lot": "Q01"
    },
    {
      "id": "Z02",
      "name": "Return",
      "role": "Interlock",
      "count": 1,
      "layers": 2,
      "size": "19.5x58",
      "lot": "Z02"
    },
    {
      "id": "AX",
      "name": "Axle",
      "role": "Axle decoder",
      "count": 2,
      "layers": 2,
      "size": "27.8x30",
      "lot": "Axle"
    },
    {
      "id": "HA",
      "name": "Hub",
      "role": "Hub sensor",
      "count": 4,
      "layers": 2,
      "size": "50x50",
      "lot": "Hub"
    }
  ],
  "prices": {
    "B20 / CBM-5015BF-045-348-20": [
      "Catalogue",
      1,
      "CAD",
      18.22
    ],
    "B28 / EEU-FR1C471B": [
      "Catalogue",
      2,
      "CAD",
      1.17
    ],
    "B41 / SN74AHCT125N": [
      "Catalogue",
      1,
      "CAD",
      1.48
    ],
    "B72 / INA260AIPWR": [
      "Catalogue",
      1,
      "CAD",
      9.88
    ],
    "AA-J4 / TSW-103-07-G-S": [
      "Catalogue",
      1,
      "CAD",
      0.4
    ],
    "AA-J5 / TSW-103-07-G-S": [
      "Catalogue",
      1,
      "CAD",
      0.4
    ],
    "AA-J6 / TSW-103-07-G-S": [
      "Catalogue",
      1,
      "CAD",
      0.4
    ],
    "AA-U1 / PCA9685PW,118": [
      "Catalogue",
      1,
      "CAD",
      6.16
    ],
    "AA-Y1 / ASFL1-24.576MHZ-EC-T": [
      "Catalogue",
      1,
      "CAD",
      3.17
    ],
    "AA-U4 / SN74LVC1G74DCTR": [
      "Catalogue",
      1,
      "CAD",
      1.23
    ],
    "AA-U7 / TPS22990DMLR": [
      "Catalogue",
      1,
      "CAD",
      1.88
    ],
    "AA-U8 / SN74LVC3G06DCUR": [
      "Catalogue",
      1,
      "CAD",
      0.81
    ],
    "AA-U15 / SN74LVC1G74DCTR": [
      "Catalogue",
      1,
      "CAD",
      1.23
    ],
    "AA-U17 / TLV809K33DBZR": [
      "Catalogue",
      1,
      "CAD",
      1.03
    ],
    "AA-U9 / AQY412S": [
      "Catalogue",
      1,
      "CAD",
      8.17
    ],
    "AA-U10 / AQY412S": [
      "Catalogue",
      1,
      "CAD",
      8.17
    ],
    "AA-U11 / AQY412S": [
      "Catalogue",
      1,
      "CAD",
      8.17
    ],
    "Q-1 / ADS7828E/250": [
      "Catalogue",
      2,
      "CAD",
      16.92
    ],
    "AF10 / 7201SYCQE": [
      "Catalogue",
      2,
      "CAD",
      25.65
    ],
    "AJ01 / 6SEPC560MW": [
      "Catalogue",
      2,
      "CAD",
      2.18
    ],
    "AGB1 / TPSM63606RDLR": [
      "Catalogue",
      2,
      "CAD",
      26.64
    ],
    "AGB3 / GRM32ER71A476KE15L": [
      "Catalogue",
      4,
      "CAD",
      1.34
    ],
    "AK-R / RCER71E226MWK1H03B": [
      "Catalogue",
      3,
      "CAD",
      2.27
    ],
    "HA-U / TMAG5273A1QDBVR": [
      "Catalogue",
      4,
      "CAD",
      1.58
    ],
    "ZHP / ZHR-4": [
      "Catalogue",
      13,
      "CAD",
      0.16
    ],
    "LOCAL-SLW1 / SLW-101-01-G-S": [
      "Catalogue",
      2,
      "CAD",
      0.46
    ],
    "LOCAL-SLW4 / SLW-104-01-G-S": [
      "Catalogue",
      2,
      "CAD",
      1.29
    ],
    "LOCAL-TSW4 / TSW-104-05-G-S": [
      "Catalogue",
      2,
      "CAD",
      1.16
    ],
    "LOCAL-SLW5 / SLW-105-01-G-S": [
      "Catalogue",
      2,
      "CAD",
      1.56
    ],
    "LOCAL-TSW5 / TSW-105-05-G-S": [
      "Catalogue",
      2,
      "CAD",
      0.92
    ],
    "SLW4 / SLW-104-01-G-S": [
      "Catalogue",
      4,
      "CAD",
      1.29
    ],
    "TSW4 / TSW-104-05-G-S": [
      "Catalogue",
      4,
      "CAD",
      1.16
    ],
    "SLW8 / SLW-108-01-G-S": [
      "Catalogue",
      4,
      "CAD",
      3.07
    ],
    "TSW8 / TSW-108-05-G-S": [
      "Catalogue",
      4,
      "CAD",
      1.92
    ],
    "SLW5 / SLW-105-01-G-S": [
      "Catalogue",
      1,
      "CAD",
      1.56
    ],
    "B01 / Metal shaft TT with quadrature 4195": [
      "Catalogue",
      4,
      "CAD",
      15.0
    ],
    "B05 / Metal gear servo 1143": [
      "Catalogue",
      3,
      "USD",
      9.95
    ],
    "B09 / Dual H-bridge 2130": [
      "Catalogue",
      2,
      "USD",
      10.95
    ],
    "B10 / Controller ESP32-S3-DevKitC-1U-N16R8": [
      "Catalogue",
      1,
      "CAD",
      19.07
    ],
    "B11 / 2.4 GHz dipole 944": [
      "Catalogue",
      1,
      "USD",
      7.95
    ],
    "B12 / U.FL to RP-SMA 852": [
      "Catalogue",
      1,
      "USD",
      3.95
    ],
    "B15 / Sonar 3942": [
      "Catalogue",
      1,
      "USD",
      3.95
    ],
    "B56 / 5 V motor supply D24V25F5 / 2850": [
      "Catalogue",
      1,
      "USD",
      25.95
    ],
    "AV02 / MinIMU-9 v6 2862": [
      "Catalogue",
      1,
      "USD",
      29.95
    ],
    "Y22 / Protected 3S1P pack 3s1pmj1": [
      "Catalogue",
      1,
      "USD",
      26.99
    ],
    "Wheel sets with magnets and adhesives": [
      "Project",
      4,
      "CAD",
      19.2998
    ],
    "Bare PCB sets / one fifth of US$360.90": [
      "Project",
      1,
      "USD",
      72.18
    ],
    "Y17 / Y18 hardware": [
      "Project",
      12,
      "CAD",
      0.095
    ],
    "Q-4 / Semitec 223F micro probes": [
      "Unquoted",
      10,
      "USD",
      18.0
    ],
    "BLE and camera": [
      "Allowance",
      1,
      "CAD",
      32.0
    ],
    "Hardware, shims, screws and nuts": [
      "Allowance",
      1,
      "CAD",
      36.0
    ],
    "Wire cut lengths and protection": [
      "Allowance",
      1,
      "CAD",
      65.0
    ],
    "Bonding, films and thermal supplies used": [
      "Allowance",
      1,
      "CAD",
      22.0
    ],
    "Plug and socket hardware, contacts and power connectors": [
      "Allowance",
      1,
      "CAD",
      46.0
    ],
    "G10 cuts, sheet stock, machining and spacers": [
      "Allowance",
      1,
      "CAD",
      110.0
    ],
    "Printed parts, pads and other custom parts": [
      "Allowance",
      1,
      "CAD",
      40.0
    ],
    "Remaining ICs, passives, fuses and heat sinks": [
      "Allowance",
      1,
      "CAD",
      45.0
    ],
    "Y50 + Y51 + Y53 / charger, adapter lead and AC cord": [
      "Charger",
      1,
      "USD",
      62.25
    ],
    "Y52 / XT30 adapter plug allowance": [
      "Charger",
      1,
      "CAD",
      3.0
    ]
  }
};
