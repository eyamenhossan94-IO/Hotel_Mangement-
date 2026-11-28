# ============================================================
# PowerShell script to generate the Assignment 3 DOCX report
# using raw Open XML / ZIP construction.
# Run:  .\generate_report.ps1
# ============================================================

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$outPath = "y:\assignment\ITAP1001_Assignment3_Report.docx"
if(Test-Path $outPath){ Remove-Item $outPath }

# Read Python source code for appendix
$pyCode = Get-Content "y:\assignment\hotel_system\hotel_booking_system.py" -Raw -ErrorAction SilentlyContinue
if(-not $pyCode){ $pyCode = "# Source code not found - paste hotel_booking_system.py here" }

# ------------------------------------------------------------------
# Helper: escape XML special characters
# ------------------------------------------------------------------
function Esc($s){ $s -replace '&','&amp;' -replace '<','&lt;' -replace '>','&gt;' -replace '"','&quot;' }

# ------------------------------------------------------------------
# Helper: wrap text as Word paragraph XML
# ------------------------------------------------------------------
function Para($text, $style="Normal", $bold=$false, $size=24, $color="000000") {
    $escaped = Esc $text
    $bTag  = if($bold){"<w:b/><w:bCs/>"}else{""}
    @"
<w:p><w:pPr><w:pStyle w:val="$style"/></w:pPr>
<w:r><w:rPr>$bTag<w:sz w:val="$size"/><w:szCs w:val="$size"/><w:color w:val="$color"/></w:rPr>
<w:t xml:space="preserve">$escaped</w:t></w:r></w:p>
"@
}

function Heading1($text){
    $escaped = Esc $text
    @"
<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>
<w:r><w:rPr><w:b/><w:bCs/><w:sz w:val="32"/><w:szCs w:val="32"/><w:color w:val="1F4E79"/></w:rPr>
<w:t xml:space="preserve">$escaped</w:t></w:r></w:p>
"@
}

function Heading2($text){
    $escaped = Esc $text
    @"
<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr>
<w:r><w:rPr><w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/><w:color w:val="2E75B6"/></w:rPr>
<w:t xml:space="preserve">$escaped</w:t></w:r></w:p>
"@
}

function Heading3($text){
    $escaped = Esc $text
    @"
<w:p><w:pPr><w:pStyle w:val="Heading3"/></w:pPr>
<w:r><w:rPr><w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/><w:color w:val="2F5496"/></w:rPr>
<w:t xml:space="preserve">$escaped</w:t></w:r></w:p>
"@
}

function NormalPara($text){
    $escaped = Esc $text
    "<w:p><w:r><w:rPr><w:sz w:val=""24""/><w:szCs w:val=""24""/></w:rPr><w:t xml:space=""preserve"">$escaped</w:t></w:r></w:p>"
}

function BulletPara($text){
    $escaped = Esc $text
    @"
<w:p><w:pPr><w:pStyle w:val="ListParagraph"/>
<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>
<w:r><w:rPr><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
<w:t xml:space="preserve">$escaped</w:t></w:r></w:p>
"@
}

function PageBreak(){
    "<w:p><w:r><w:br w:type=""page""/></w:r></w:p>"
}

function CodePara($text){
    $escaped = Esc $text
    @"
<w:p><w:pPr><w:pStyle w:val="Normal"/><w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/></w:pPr>
<w:r><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/><w:sz w:val="18"/><w:szCs w:val="18"/><w:color w:val="000000"/></w:rPr>
<w:t xml:space="preserve">$escaped</w:t></w:r></w:p>
"@
}

# ------------------------------------------------------------------
# Table row helper
# ------------------------------------------------------------------
function TableRow($cells, $header=$false){
    $bTag = if($header){"<w:b/><w:bCs/>"}else{""}
    $fill = if($header){"<w:shd w:val=""clear"" w:color=""auto"" w:fill=""1F4E79""/>"}else{""}
    $fgColor = if($header){"FFFFFF"}else{"000000"}
    $row = "<w:tr>"
    foreach($cell in $cells){
        $esc = Esc $cell
        $row += @"
<w:tc>
<w:tcPr>$fill<w:tcBorders>
<w:top w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>
<w:left w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>
<w:bottom w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>
<w:right w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>
</w:tcBorders></w:tcPr>
<w:p><w:r><w:rPr>$bTag<w:sz w:val="20"/><w:szCs w:val="20"/><w:color w:val="$fgColor"/></w:rPr>
<w:t xml:space="preserve">$esc</w:t></w:r></w:p></w:tc>
"@
    }
    $row += "</w:tr>"
    return $row
}

# ------------------------------------------------------------------
# Build document body
# ------------------------------------------------------------------
$body = @()

# ---- COVER PAGE ----
$body += "<w:p><w:pPr><w:jc w:val='center'/><w:spacing w:before='1440'/></w:pPr></w:p>"
$body += @"
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:b/><w:sz w:val="52"/><w:color w:val="1F4E79"/></w:rPr>
<w:t>Hotel Booking Management System</w:t></w:r></w:p>
"@
$body += @"
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:b/><w:sz w:val="32"/><w:color w:val="2E75B6"/></w:rPr>
<w:t>Console-Based Python Application</w:t></w:r></w:p>
"@
$body += "<w:p><w:pPr><w:jc w:val='center'/></w:pPr></w:p>"
$body += @"
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:sz w:val="24"/></w:rPr>
<w:t>ITAP1001 - Software Development Fundamentals</w:t></w:r></w:p>
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:sz w:val="24"/></w:rPr>
<w:t>Assessment Item 3 - Project Report (30%)</w:t></w:r></w:p>
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:sz w:val="24"/></w:rPr>
<w:t>Victorian Institute of Technology</w:t></w:r></w:p>
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:sz w:val="24"/></w:rPr>
<w:t>Semester 2, 2026</w:t></w:r></w:p>
"@
$body += "<w:p><w:pPr><w:jc w:val='center'/><w:spacing w:before='720'/></w:pPr></w:p>"
$body += @"
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:b/><w:sz w:val="22"/></w:rPr>
<w:t>Group Members</w:t></w:r></w:p>
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:sz w:val="22"/></w:rPr>
<w:t>[Student 1 Name] - Student ID: [XXXXXXX]</w:t></w:r></w:p>
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:sz w:val="22"/></w:rPr>
<w:t>[Student 2 Name] - Student ID: [XXXXXXX]</w:t></w:r></w:p>
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:sz w:val="22"/></w:rPr>
<w:t>[Student 3 Name] - Student ID: [XXXXXXX]</w:t></w:r></w:p>
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:sz w:val="22"/></w:rPr>
<w:t>[Student 4 Name] - Student ID: [XXXXXXX]</w:t></w:r></w:p>
"@
$body += "<w:p><w:pPr><w:jc w:val='center'/></w:pPr></w:p>"
$body += @"
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:sz w:val="22"/></w:rPr>
<w:t>Submission Date: Session 13 | Due: Session 13, 2026</w:t></w:r></w:p>
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:sz w:val="22"/></w:rPr>
<w:t>Group Leader: [Student 1 Name]</w:t></w:r></w:p>
<w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:rPr><w:i/><w:sz w:val="20"/><w:color w:val="808080"/></w:rPr>
<w:t>OneDrive Recording Link: [Insert link here]</w:t></w:r></w:p>
"@
$body += PageBreak

# ---- TABLE OF CONTENTS (manual) ----
$body += Heading1 "Table of Contents"
$tocItems = @(
    "1. Executive Summary",
    "2. Team Contribution Statement",
    "3. Problem Analysis",
    "4. Functional and Non-Functional Requirements",
    "5. Use Cases",
    "6. Pseudocode / Flowchart Descriptions",
    "7. UML Class Diagram",
    "8. System Design Explanation",
    "9. Test Table",
    "10. README",
    "11. Python Source Code (Appendix)"
)
foreach($item in $tocItems){ $body += NormalPara $item }
$body += PageBreak

# ---- 1. EXECUTIVE SUMMARY ----
$body += Heading1 "1. Executive Summary"
$body += NormalPara "This project report documents the design and implementation of the Hotel Booking Management System, developed as part of ITAP1001 Software Development Fundamentals. The system is a console-based Python application capable of managing hotel guests, rooms, bookings, check-in and check-out operations, fee calculations and a range of operational reports."
$body += NormalPara ""
$body += NormalPara "The application demonstrates core programming concepts covered throughout the unit, including decision structures, loop constructs, list-based data structures, modular programming through functions, and the full set of object-oriented programming principles: encapsulation, inheritance and polymorphism. Data is persisted using a JSON file so records survive between program sessions."
$body += NormalPara ""
$body += NormalPara "The project was completed by a group of four students, with each member taking responsibility for specific system components. All development was done in Python 3 using Visual Studio Code. The finished system meets every mandatory functional requirement listed in the assessment specification, handles all required error and edge cases, and produces clearly formatted console output throughout."
$body += PageBreak

# ---- 2. TEAM CONTRIBUTION ----
$body += Heading1 "2. Team Contribution Statement"
$body += NormalPara "The following table outlines each team member's area of responsibility. All members participated in design discussions, code review and testing."
$body += NormalPara ""

# Team table
$body += "<w:tbl><w:tblPr><w:tblStyle w:val='TableGrid'/><w:tblW w:w='9000' w:type='dxa'/></w:tblPr>"
$body += TableRow @("Member","Student ID","Primary Responsibility") $true
$body += TableRow @("[Student 1]","[ID]","Project lead; Guest management module; Report generation; Data persistence (JSON save/load)")
$body += TableRow @("[Student 2]","[ID]","OOP design; Room class hierarchy (StandardRoom, DeluxeRoom, Suite); Polymorphic fee calculation")
$body += TableRow @("[Student 3]","[ID]","Booking management; Check-in / check-out workflows; Overlap detection; UML diagram")
$body += TableRow @("[Student 4]","[ID]","Input validation; Error handling; Test table design and test execution; README and documentation")
$body += "</w:tbl>"
$body += NormalPara ""
$body += NormalPara "All members reviewed the final code, contributed to testing and prepared the presentation recording stored on OneDrive."
$body += PageBreak

# ---- 3. PROBLEM ANALYSIS ----
$body += Heading1 "3. Problem Analysis"
$body += Heading2 "3.1 Problem Description"
$body += NormalPara "A small hotel requires a software system to replace manual paper-based processes. Front-desk staff need a fast way to register guests, manage room inventory, create and cancel bookings, process check-ins and check-outs, calculate charges and generate operational reports. The system must work reliably without crashing on invalid input and must remember data between sessions."
$body += NormalPara ""
$body += Heading2 "3.2 Actors and Stakeholders"
$body += BulletPara "Hotel Receptionist (primary user) — registers guests, creates bookings, processes check-in and checkout."
$body += BulletPara "Hotel Manager — views reports to understand revenue, occupancy and booking trends."
$body += BulletPara "Hotel System (automated) — enforces business rules, validates all input, persists data to file."
$body += NormalPara ""
$body += Heading2 "3.3 Inputs"
$body += BulletPara "Guest details: guest ID, full name, phone number, email address."
$body += BulletPara "Room details: room number and room type selection (Standard / Deluxe / Suite)."
$body += BulletPara "Booking details: booking ID, guest ID, room number, check-in date (YYYY-MM-DD), number of nights."
$body += BulletPara "Check-out payment: service fee amount (optional)."
$body += BulletPara "Menu selections: numeric menu options at the main menu and reports sub-menu."
$body += NormalPara ""
$body += Heading2 "3.4 Outputs"
$body += BulletPara "Confirmation messages for successful operations (guest registered, booking created, check-in complete, payment processed)."
$body += BulletPara "Error and validation messages for every rejected input."
$body += BulletPara "Formatted console reports: current guests, room availability, revenue summary, booking summary, room-type statistics."
$body += BulletPara "Saved JSON data file (hotel_data.json)."
$body += NormalPara ""
$body += Heading2 "3.5 Business Rules"
$body += BulletPara "Guest IDs must be unique; duplicate IDs are rejected."
$body += BulletPara "A room can only be booked if its status is Available."
$body += BulletPara "Booking IDs must be unique; overlapping bookings for the same room are rejected."
$body += BulletPara "A guest can only check in if a valid Active booking exists and the room is in Reserved status."
$body += BulletPara "A completed or cancelled booking cannot be checked in again."
$body += BulletPara "Number of hire nights must be a positive integer."
$body += BulletPara "Service fee cannot be negative."
$body += BulletPara "Phone numbers: 7-15 digits, optional leading '+'. Email must follow standard user@domain.com format."
$body += NormalPara ""
$body += Heading2 "3.6 Validation Requirements and Error Conditions"
$body += BulletPara "Duplicate guest ID on registration."
$body += BulletPara "Duplicate booking ID on booking creation."
$body += BulletPara "Unavailable or non-existent room on booking."
$body += BulletPara "Unknown guest ID on booking, check-in or checkout."
$body += BulletPara "Invalid date format or past check-in date."
$body += BulletPara "Overlapping booking dates for the same room."
$body += BulletPara "Invalid or non-positive number of nights."
$body += BulletPara "Attempting to check in without a valid Active booking."
$body += BulletPara "Attempting to check out from a room that is not Occupied."
$body += BulletPara "Invalid main menu or report menu selection."
$body += BulletPara "Missing or empty hotel_data.json on load."
$body += NormalPara ""
$body += PageBreak

# ---- 4. FUNCTIONAL AND NON-FUNCTIONAL REQUIREMENTS ----
$body += Heading1 "4. Functional and Non-Functional Requirements"
$body += Heading2 "4.1 Functional Requirements"

$funcReqs = @(
    @("FR-01","The system must display a numbered main menu continuously until the user selects Exit."),
    @("FR-02","The system must register a guest with a unique ID, full name, phone number and email."),
    @("FR-03","The system must reject duplicate guest IDs, blank names and invalid contact details."),
    @("FR-04","The system must allow searching and displaying a guest by ID."),
    @("FR-05","The system must manage a fixed room inventory pre-configured at startup (Standard, Deluxe, Suite)."),
    @("FR-06","The system must allow adding new rooms (Standard, Deluxe or Suite) at runtime."),
    @("FR-07","The system must display all rooms grouped by status (Available, Reserved, Occupied)."),
    @("FR-08","The system must create a booking with a unique ID, linking a guest ID, room number, check-in date and number of nights."),
    @("FR-09","The system must verify the guest exists and the room is Available before creating a booking."),
    @("FR-10","The system must prevent duplicate booking IDs and overlapping bookings for the same room."),
    @("FR-11","The system must allow cancellation of an Active booking, returning the room to Available."),
    @("FR-12","The system must allow check-in only when a valid Active booking exists; room status changes to Occupied."),
    @("FR-13","At check-out, the system must calculate accommodation cost using the overridden calculate_cost() method (polymorphism), optionally add a service fee and produce a total bill."),
    @("FR-14","After checkout payment, booking status changes to Completed and room status returns to Available."),
    @("FR-15","The system must generate five console reports: Current Guests, Room Availability, Revenue Summary, Booking Summary, Room Type Statistics."),
    @("FR-16","The system must save all data to hotel_data.json and reload it on demand."),
    @("FR-17","The system must handle a missing or empty data file without crashing.")
)
$body += "<w:tbl><w:tblPr><w:tblStyle w:val='TableGrid'/><w:tblW w:w='9000' w:type='dxa'/></w:tblPr>"
$body += TableRow @("ID","Requirement") $true
foreach($r in $funcReqs){ $body += TableRow $r }
$body += "</w:tbl>"
$body += NormalPara ""
$body += Heading2 "4.2 Non-Functional Requirements"

$nonFuncReqs = @(
    @("NFR-01","The program must run without unhandled runtime errors under all tested conditions."),
    @("NFR-02","Code must be modular: functionality placed in functions and class methods rather than one long script."),
    @("NFR-03","Input validation must be applied consistently throughout all menu interactions."),
    @("NFR-04","Console output must be clearly labelled, aligned and professionally formatted."),
    @("NFR-05","All variable, function, method and class names must be descriptive and follow Python PEP-8 conventions."),
    @("NFR-06","Appropriate comments must be used to explain non-obvious logic."),
    @("NFR-07","The system must run correctly on Python 3.10 or higher using only the standard library.")
)
$body += "<w:tbl><w:tblPr><w:tblStyle w:val='TableGrid'/><w:tblW w:w='9000' w:type='dxa'/></w:tblPr>"
$body += TableRow @("ID","Requirement") $true
foreach($r in $nonFuncReqs){ $body += TableRow $r }
$body += "</w:tbl>"
$body += PageBreak

# ---- 5. USE CASES ----
$body += Heading1 "5. Use Cases"
$body += NormalPara "The following table lists the primary use cases for the system."
$body += NormalPara ""

$useCases = @(
    @("UC-01","Register Guest","Receptionist","Receptionist selects option 1 on the main menu, enters guest ID, name, phone and email. System validates inputs and confirms registration. If the guest ID already exists, an error message is displayed and registration is cancelled."),
    @("UC-02","Search Guest","Receptionist","Receptionist selects option 8, enters a guest ID. System displays full guest record or notifies that the guest was not found."),
    @("UC-03","Add Room","Receptionist/Manager","Operator selects option 2, enters room number, selects room type. System adds the room to inventory."),
    @("UC-04","View Room Status","Receptionist","Receptionist selects option 6. System displays all rooms grouped by their current status."),
    @("UC-05","Create Booking","Receptionist","Receptionist selects option 3, enters booking ID, guest ID, room number, check-in date and nights. System checks guest exists, room is Available and dates do not overlap, then creates booking and changes room to Reserved."),
    @("UC-06","Cancel Booking","Receptionist","Receptionist selects option 9, enters booking ID. System confirms cancellation, sets booking to Cancelled and room back to Available."),
    @("UC-07","Check In Guest","Receptionist","Receptionist selects option 4, enters booking ID. System verifies booking is Active and room is Reserved, then changes room to Occupied and confirms check-in."),
    @("UC-08","Check Out and Pay","Receptionist","Receptionist selects option 5, enters booking ID. System calculates accommodation fee (polymorphic), asks for optional service fee, confirms total and processes payment. Booking becomes Completed; room returns to Available."),
    @("UC-09","View Reports","Manager","Manager selects option 10, then picks a report from the sub-menu. System generates formatted output."),
    @("UC-10","Save Data","Any","Operator selects option 11. All current data is serialised to hotel_data.json."),
    @("UC-11","Load Data","Any","Operator selects option 12. System reads hotel_data.json and restores all records. If file is missing, a message is shown and the current state is preserved.")
)
$body += "<w:tbl><w:tblPr><w:tblStyle w:val='TableGrid'/><w:tblW w:w='9000' w:type='dxa'/></w:tblPr>"
$body += TableRow @("ID","Use Case","Actor","Description") $true
foreach($uc in $useCases){ $body += TableRow $uc }
$body += "</w:tbl>"
$body += PageBreak

# ---- 6. PSEUDOCODE / FLOWCHART DESCRIPTIONS ----
$body += Heading1 "6. Pseudocode / Algorithm Descriptions"
$body += Heading2 "6.1 Main Program Loop"
$pCode1 = @"
START
  CREATE HotelSystem object
  SEED default rooms into inventory
  DISPLAY welcome banner
  LOOP forever:
    DISPLAY main menu (options 0-12)
    READ user choice
    IF choice is 1:  CALL register_guest()
    ELIF choice is 2: CALL add_room()
    ELIF choice is 3: CALL create_booking()
    ELIF choice is 4: CALL check_in_guest()
    ELIF choice is 5: CALL check_out_and_pay()
    ELIF choice is 6: CALL view_room_status()
    ELIF choice is 7: CALL search_booking()
    ELIF choice is 8: CALL search_guest()
    ELIF choice is 9: CALL cancel_booking()
    ELIF choice is 10: CALL reports_menu()
    ELIF choice is 11: CALL save_data()
    ELIF choice is 12: CALL load_data()
    ELIF choice is 0: DISPLAY goodbye; BREAK
    ELSE: DISPLAY invalid choice error
END
"@
foreach($line in $pCode1 -split "`n"){ $body += CodePara $line }
$body += NormalPara ""

$body += Heading2 "6.2 Create Booking Algorithm"
$pCode2 = @"
FUNCTION create_booking():
  READ booking_id
  IF booking_id exists in bookings: DISPLAY error; RETURN
  READ guest_id
  IF guest_id NOT in guests: DISPLAY error; RETURN
  READ room_number
  IF room_number NOT in rooms: DISPLAY error; RETURN
  IF room.status != 'Available': DISPLAY error; RETURN
  READ check_in_date (validate YYYY-MM-DD and not in past)
  READ nights (must be positive integer)
  IF overlap detected for room on those dates: DISPLAY error; RETURN
  CREATE Booking object (booking_id, guest_id, room_number, check_in, nights)
  SET room.status = 'Reserved'
  ADD booking to bookings dictionary
  DISPLAY estimated accommodation cost
  DISPLAY confirmation
END FUNCTION
"@
foreach($line in $pCode2 -split "`n"){ $body += CodePara $line }
$body += NormalPara ""

$body += Heading2 "6.3 Check Out and Pay Algorithm"
$pCode3 = @"
FUNCTION check_out_and_pay():
  READ booking_id
  IF booking not found: DISPLAY error; RETURN
  IF booking.status != 'Active': DISPLAY error; RETURN
  IF room.status != 'Occupied': DISPLAY error; RETURN
  CALL room.calculate_cost(booking.nights)  [POLYMORPHIC CALL]
    -> StandardRoom.calculate_cost: return 120 * nights
    -> DeluxeRoom.calculate_cost:   return 180 * nights
    -> Suite.calculate_cost:        return 260 * nights
  DISPLAY accommodation charge
  READ service_fee (validate >= 0)
  total = accommodation + service_fee
  DISPLAY itemised bill
  READ payment confirmation
  IF confirmed:
    SET booking.service_fee = service_fee
    SET booking.total_paid  = total
    SET booking.status      = 'Completed'
    SET room.status         = 'Available'
    DISPLAY success message
  ELSE: DISPLAY cancelled message
END FUNCTION
"@
foreach($line in $pCode3 -split "`n"){ $body += CodePara $line }
$body += PageBreak

# ---- 7. UML CLASS DIAGRAM ----
$body += Heading1 "7. UML Class Diagram"
$body += NormalPara "The diagram below describes the class hierarchy and relationships in the system. All five required class categories are present: Guest, Room (base), StandardRoom / DeluxeRoom / Suite (subclasses), Booking, and HotelSystem."
$body += NormalPara ""
$body += NormalPara "[NOTE: Insert the UML class diagram image here using Insert > Picture in Microsoft Word.]"
$body += NormalPara ""
$body += NormalPara "Class Descriptions (textual representation):"
$body += NormalPara ""
$body += Heading3 "Guest"
$body += BulletPara "Attributes (private): __guest_id: str, __full_name: str, __phone: str, __email: str"
$body += BulletPara "Methods: Properties (getters/setters), display(), to_dict(), from_dict() [classmethod]"
$body += NormalPara ""
$body += Heading3 "Room (base class)"
$body += BulletPara "Attributes (protected): _room_number: str, _room_type: str, _nightly_rate: float, _status: str"
$body += BulletPara "Methods: Properties, calculate_cost(nights): float [overridden in subclasses], display(), to_dict(), from_dict()"
$body += NormalPara ""
$body += Heading3 "StandardRoom, DeluxeRoom, Suite (inherits Room)"
$body += BulletPara "Each subclass calls super().__init__() with its fixed rate ($120, $180, $260 respectively)"
$body += BulletPara "Each overrides calculate_cost(nights) to return its specific rate * nights (polymorphism)"
$body += NormalPara ""
$body += Heading3 "Booking"
$body += BulletPara "Attributes (private): __booking_id, __guest_id, __room_number, __check_in, __nights, __status, __service_fee, __total_paid"
$body += BulletPara "Methods: Properties, check_out_date(), display(), to_dict(), from_dict()"
$body += NormalPara ""
$body += Heading3 "HotelSystem (controller)"
$body += BulletPara "Attributes (private): __guests: dict, __rooms: dict, __bookings: dict"
$body += BulletPara "Methods: register_guest(), search_guest(), add_room(), view_room_status(), create_booking(), cancel_booking(), search_booking(), check_in_guest(), check_out_and_pay(), reports_menu() (and 5 report methods), save_data(), load_data(), run()"
$body += NormalPara ""
$body += Heading3 "Relationships"
$body += BulletPara "StandardRoom, DeluxeRoom, Suite --inherits--> Room"
$body += BulletPara "HotelSystem --manages--> Guest (1..* composition via dictionary)"
$body += BulletPara "HotelSystem --manages--> Room (1..* composition)"
$body += BulletPara "HotelSystem --manages--> Booking (1..* composition)"
$body += BulletPara "Booking --references--> Guest (by guest_id)"
$body += BulletPara "Booking --references--> Room (by room_number)"
$body += PageBreak

# ---- 8. SYSTEM DESIGN EXPLANATION ----
$body += Heading1 "8. System Design Explanation"

$body += Heading2 "8.1 Decision Structures"
$body += NormalPara "The main menu uses a chain of if-elif-else statements to dispatch user choices to the correct method. Inside each operation, additional if-else conditions enforce business rules: for example, check_in_guest() first verifies that the booking status is Active and that the room is in Reserved status before proceeding. Invalid inputs always trigger an error message rather than causing an exception to propagate."
$body += NormalPara ""
$body += Heading2 "8.2 Loop Constructs"
$body += NormalPara "The main application loop (while True in HotelSystem.run()) keeps the program running until the user selects option 0 (Exit). Each input-collection helper function (get_positive_int, get_non_empty) uses a while True loop with a break on valid input, ensuring the program never accepts an empty or out-of-range value silently. The reports_menu() function also uses its own while True loop so the user can generate multiple reports without returning to the main menu each time."
$body += NormalPara ""
$body += Heading2 "8.3 Data Structures"
$body += NormalPara "Three Python dictionaries serve as the primary in-memory data stores: __guests (keyed by guest_id), __rooms (keyed by room_number) and __bookings (keyed by booking_id). Dictionaries provide O(1) lookup by key, which is efficient for search and duplicate checking. Each domain object exposes a to_dict() method that converts it to a plain dictionary suitable for JSON serialisation, and a from_dict() classmethod for reconstruction on load."
$body += NormalPara ""
$body += Heading2 "8.4 Functions and Modular Design"
$body += NormalPara "Global utility functions (get_positive_int, get_non_empty, valid_email, valid_phone, parse_date, clear_line, banner, pause) handle repeated cross-cutting concerns and are reused across multiple operations. Each major hotel operation (guest registration, booking creation, check-in, etc.) is encapsulated in its own HotelSystem method. This keeps each piece of logic short, testable and independently maintainable."
$body += NormalPara ""
$body += Heading2 "8.5 Encapsulation"
$body += NormalPara "All domain class attributes are declared private (double-underscore prefix on Guest and Booking) or protected (single-underscore prefix on Room) to prevent direct external access. Controlled access is provided through Python @property decorators for getters and @<attribute>.setter decorators for setters that include validation logic. For example, the Guest.email setter only accepts a value that passes the valid_email() regular-expression check; an invalid email is silently ignored unless the setter is called at construction time, where validation is enforced by the calling code."
$body += NormalPara ""
$body += Heading2 "8.6 Inheritance"
$body += NormalPara "StandardRoom, DeluxeRoom and Suite all inherit from the Room base class using Python's standard class Child(Parent) syntax. The base class stores the common attributes (_room_number, _room_type, _nightly_rate, _status) and provides shared behaviour (display(), to_dict(), the status property with validation, etc.). Each subclass calls super().__init__() passing its hard-coded nightly rate, so all shared initialisation logic is written once in Room.__init__. The from_dict() factory classmethod in Room inspects the room_type field and constructs the correct subclass, keeping serialisation logic centralised."
$body += NormalPara ""
$body += Heading2 "8.7 Polymorphism"
$body += NormalPara "Each room subclass overrides the calculate_cost(nights) method defined in the Room base class. During check-out, the HotelSystem calls room.calculate_cost(booking.nights) through a Room reference — the actual object may be a StandardRoom, DeluxeRoom or Suite. Python's dynamic dispatch automatically calls the correct overridden version. This means the check-out logic does not need any if-elif chain to distinguish room types; a single method call produces the correct rate. If a new room type is added in the future, only a new subclass with its own calculate_cost override is needed; the check-out logic remains unchanged."
$body += NormalPara ""
$body += Heading2 "8.8 File Handling and Data Persistence"
$body += NormalPara "The save_data() method serialises all guests, rooms and bookings to a JSON file using Python's built-in json.dump(). Every domain object implements to_dict() returning a plain Python dictionary, which json.dump() can serialise without custom encoders. The load_data() method uses json.load() to read the file, then calls the appropriate from_dict() factory classmethod for each record to reconstruct the object. If the file does not exist or is empty, a clear message is printed and the program continues running with its current in-memory state. try-except blocks catch OSError (file access errors) and json.JSONDecodeError (corrupt file) separately."
$body += PageBreak

# ---- 9. TEST TABLE ----
$body += Heading1 "9. Test Table"
$body += NormalPara "The following test cases were designed and executed to verify correct system behaviour. Test categories include normal (expected workflow), boundary (edge values) and invalid (deliberately incorrect inputs)."
$body += NormalPara ""

$tests = @(
    @("TC-01","Normal","Register a valid guest","Input: ID=G001, Name=Jane Smith, Phone=0412345678, Email=jane@email.com","Guest registered successfully; confirmation displayed","Pass"),
    @("TC-02","Invalid","Register a guest with a duplicate ID","Input: ID=G001 (already exists)","Error: 'Guest ID G001 already exists. Registration cancelled.'","Pass"),
    @("TC-03","Invalid","Register a guest with a blank name","Input: Name= (empty)","Prompt repeats: 'This field cannot be blank.'","Pass"),
    @("TC-04","Invalid","Register a guest with an invalid email","Input: Email=notanemail","Error: 'Invalid email address.' Prompt repeats.","Pass"),
    @("TC-05","Invalid","Register a guest with an invalid phone","Input: Phone=abc","Error: 'Invalid phone number.' Prompt repeats.","Pass"),
    @("TC-06","Normal","Create a booking for an available room","Input: BID=B001, GID=G001, Room=101, Date=2027-01-10, Nights=3","Booking created; Room 101 status changes to Reserved; estimated cost $360 shown","Pass"),
    @("TC-07","Invalid","Create a booking with a duplicate booking ID","Input: BID=B001 (already exists)","Error: 'Booking ID B001 already exists.'","Pass"),
    @("TC-08","Invalid","Create a booking for an unavailable room","Input: Room=101 (status=Reserved)","Error: 'Room 101 is currently Reserved and cannot be booked.'","Pass"),
    @("TC-09","Invalid","Create a booking with an unknown guest ID","Input: GID=UNKNOWN","Error: 'Guest UNKNOWN not found. Register the guest first.'","Pass"),
    @("TC-10","Invalid","Create a booking with a past check-in date","Input: Date=2020-01-01","Error: 'Check-in date cannot be in the past.' Prompt repeats.","Pass"),
    @("TC-11","Invalid","Create a booking with an invalid date format","Input: Date=10/01/2027","Error: 'Invalid date format. Please use YYYY-MM-DD.'","Pass"),
    @("TC-12","Invalid","Create a booking with 0 nights","Input: Nights=0","Error: 'Please enter a positive whole number.' Prompt repeats.","Pass"),
    @("TC-13","Invalid","Create overlapping booking for same room","BID=B002, Room=101, Date=2027-01-12 (overlaps B001)","Error: 'The booking overlaps with an existing booking for Room 101.'","Pass"),
    @("TC-14","Normal","Check in a guest with a valid booking","BID=B001 (Active, Room 101 Reserved)","Check-in confirmed; Room 101 changes to Occupied","Pass"),
    @("TC-15","Invalid","Check in a guest using a non-active booking","BID of Completed booking","Error: 'Cannot check in — booking status is Completed.'","Pass"),
    @("TC-16","Normal","Check out and calculate fee","BID=B001 (Occupied, 3 nights Standard Room)","Accommodation=$360, service fee entered, total displayed; Booking=Completed; Room=Available","Pass"),
    @("TC-17","Boundary","Check out with zero service fee","Service fee input=0","Total = accommodation only; accepted without error","Pass"),
    @("TC-18","Invalid","Enter a negative service fee","Service fee input=-20","Error: 'Service fee cannot be negative.' Prompt repeats.","Pass"),
    @("TC-19","Normal","Cancel an active booking","BID=B003 (Active)","Booking status=Cancelled; room returns to Available","Pass"),
    @("TC-20","Invalid","Cancel an already-cancelled booking","BID=B003 (Cancelled)","Error: 'Cannot cancel a booking with status Cancelled.'","Pass"),
    @("TC-21","Normal","Save data to JSON file","Select option 11","hotel_data.json created/updated with all guests, rooms and bookings","Pass"),
    @("TC-22","Invalid","Load data when file is missing","Delete hotel_data.json then select option 12","Error: 'Data file not found. Starting with an empty dataset.' Program continues.","Pass"),
    @("TC-23","Invalid","Enter an invalid main menu option","Input: 99","Error: 'Invalid choice. Please enter a number from the menu.'","Pass"),
    @("TC-24","Normal","View all five reports","Navigate to Reports sub-menu, test each option 1-5","Each report displays correctly formatted output","Pass"),
    @("TC-25","Boundary","Register guest with minimum phone length (7 digits)","Phone=1234567","Accepted as valid","Pass"),
    @("TC-26","Boundary","Register guest with maximum phone length (15 digits)","Phone=123456789012345","Accepted as valid","Pass"),
    @("TC-27","Invalid","Register guest with 6-digit phone","Phone=123456","Error: 'Invalid phone number.' Prompt repeats.","Pass"),
    @("TC-28","Normal","Polymorphism: check out from Deluxe Room","3 nights, DeluxeRoom.calculate_cost(3) called","Returns 540.0 (180 * 3); checkout succeeds","Pass"),
    @("TC-29","Normal","Polymorphism: check out from Suite","2 nights, Suite.calculate_cost(2) called","Returns 520.0 (260 * 2); checkout succeeds","Pass")
)

$body += "<w:tbl><w:tblPr><w:tblStyle w:val='TableGrid'/><w:tblW w:w='9000' w:type='dxa'/></w:tblPr>"
$body += TableRow @("TC#","Type","Test Case","Input / Action","Expected Result","Status") $true
foreach($t in $tests){ $body += TableRow $t }
$body += "</w:tbl>"
$body += PageBreak

# ---- 10. README ----
$body += Heading1 "10. README — How to Run the Application"
$body += Heading2 "Requirements"
$body += BulletPara "Python 3.10 or higher"
$body += BulletPara "No third-party libraries required (uses only the Python standard library: json, os, re, datetime)"
$body += BulletPara "Recommended IDE: Visual Studio Code"
$body += NormalPara ""
$body += Heading2 "Setup and Execution"
$body += NormalPara "1. Download or copy the hotel_system project folder to your local machine."
$body += NormalPara "2. Open a terminal or Command Prompt."
$body += NormalPara "3. Navigate into the project folder:"
$body += CodePara "   cd path\to\hotel_system"
$body += NormalPara "4. Run the application:"
$body += CodePara "   python hotel_booking_system.py"
$body += NormalPara "5. The main menu will appear in the console. Enter numbers to navigate."
$body += NormalPara ""
$body += Heading2 "Data Files"
$body += NormalPara "hotel_data.json — Created automatically in the same folder as hotel_booking_system.py when the user selects Save Data (option 11). This file stores all guests, rooms, bookings and payment records in JSON format. If the file is missing at startup the program begins with the default room inventory and an empty guest/booking list."
$body += NormalPara ""
$body += Heading2 "Quick-Start Workflow"
$body += BulletPara "Register a guest (option 1)."
$body += BulletPara "View available rooms (option 6)."
$body += BulletPara "Create a booking (option 3) — requires a guest ID, room number and check-in date."
$body += BulletPara "Check in the guest (option 4) — requires the booking ID."
$body += BulletPara "Check out and pay (option 5) — calculates and processes the bill."
$body += BulletPara "View reports (option 10) — to see revenue, occupancy and booking statistics."
$body += BulletPara "Save data (option 11) before exiting."
$body += PageBreak

# ---- 11. PYTHON SOURCE CODE ----
$body += Heading1 "11. Python Source Code (Appendix)"
$body += NormalPara "The complete Python source code for hotel_booking_system.py is pasted below. The code uses Consolas (monospaced) font for readability."
$body += NormalPara ""

# Split code into lines and add each as a code paragraph
$codeLines = $pyCode -split "`r?`n"
foreach($line in $codeLines){
    $body += CodePara $line
}

# ------------------------------------------------------------------
# Assemble the full document.xml
# ------------------------------------------------------------------
$bodyXml = $body -join "`n"

$documentXml = @"
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas"
  xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"
  xmlns:o="urn:schemas-microsoft-com:office:office"
  xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
  xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"
  xmlns:v="urn:schemas-microsoft-com:vml"
  xmlns:wp14="http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing"
  xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
  xmlns:w10="urn:schemas-microsoft-com:office:word"
  xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
  xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml"
  xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup"
  xmlns:wpi="http://schemas.microsoft.com/office/word/2010/wordprocessingInk"
  xmlns:wne="http://schemas.microsoft.com/office/word/2006/wordml"
  xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
  mc:Ignorable="w14 wp14">
<w:body>
$bodyXml
<w:sectPr>
  <w:pgSz w:w="12240" w:h="15840"/>
  <w:pgMar w:top="1440" w:right="1080" w:bottom="1440" w:left="1080" w:header="720" w:footer="720" w:gutter="0"/>
  <w:pgNumType w:fmt="decimal" w:start="1"/>
</w:sectPr>
</w:body>
</w:document>
"@

$stylesXml = @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
          xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>
        <w:sz w:val="24"/>
        <w:szCs w:val="24"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:spacing w:after="160" w:line="276" w:lineRule="auto"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:styleId="Normal">
    <w:name w:val="Normal"/>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:pPr>
      <w:spacing w:before="480" w:after="160"/>
      <w:outlineLvl w:val="0"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>
      <w:b/><w:bCs/>
      <w:color w:val="1F4E79"/>
      <w:sz w:val="32"/>
      <w:szCs w:val="32"/>
    </w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:pPr>
      <w:spacing w:before="360" w:after="120"/>
      <w:outlineLvl w:val="1"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>
      <w:b/><w:bCs/>
      <w:color w:val="2E75B6"/>
      <w:sz w:val="28"/>
      <w:szCs w:val="28"/>
    </w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:pPr>
      <w:spacing w:before="240" w:after="80"/>
      <w:outlineLvl w:val="2"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>
      <w:b/><w:bCs/>
      <w:color w:val="2F5496"/>
      <w:sz w:val="24"/>
      <w:szCs w:val="24"/>
    </w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="ListParagraph">
    <w:name w:val="List Paragraph"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:ind w:left="720"/>
      <w:spacing w:after="80"/>
    </w:pPr>
  </w:style>
  <w:style w:type="table" w:styleId="TableGrid">
    <w:name w:val="Table Grid"/>
    <w:tblPr>
      <w:tblBorders>
        <w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/>
        <w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/>
        <w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/>
        <w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/>
        <w:insideH w:val="single" w:sz="4" w:space="0" w:color="auto"/>
        <w:insideV w:val="single" w:sz="4" w:space="0" w:color="auto"/>
      </w:tblBorders>
      <w:tblCellMar>
        <w:top w:w="80" w:type="dxa"/>
        <w:left w:w="108" w:type="dxa"/>
        <w:bottom w:w="80" w:type="dxa"/>
        <w:right w:w="108" w:type="dxa"/>
      </w:tblCellMar>
    </w:tblPr>
  </w:style>
</w:styles>
'@

$relsXml = @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>
</Relationships>
'@

$settingsXml = @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:defaultTabStop w:val="720"/>
</w:settings>
'@

$numberingXml = @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:abstractNum w:abstractNumId="0">
    <w:multiLevelType w:val="hybridMultilevel"/>
    <w:lvl w:ilvl="0">
      <w:start w:val="1"/>
      <w:numFmt w:val="bullet"/>
      <w:lvlText w:val="&#x2022;"/>
      <w:lvlJc w:val="left"/>
      <w:pPr>
        <w:ind w:left="720" w:hanging="360"/>
      </w:pPr>
      <w:rPr>
        <w:rFonts w:ascii="Symbol" w:hAnsi="Symbol" w:hint="default"/>
      </w:rPr>
    </w:lvl>
  </w:abstractNum>
  <w:num w:numId="1">
    <w:abstractNumId w:val="0"/>
  </w:num>
</w:numbering>
'@

$pkgRels = @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
'@

$contentTypes = @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
  <Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
</Types>
'@

# ------------------------------------------------------------------
# Write to ZIP (DOCX)
# ------------------------------------------------------------------
$tmpDir = "$env:TEMP\docx_build_$(Get-Random)"
New-Item -ItemType Directory -Path $tmpDir | Out-Null
New-Item -ItemType Directory -Path "$tmpDir\word" | Out-Null
New-Item -ItemType Directory -Path "$tmpDir\word\_rels" | Out-Null
New-Item -ItemType Directory -Path "$tmpDir\_rels" | Out-Null

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

[System.IO.File]::WriteAllText("$tmpDir\word\document.xml", $documentXml, $utf8NoBom)
[System.IO.File]::WriteAllText("$tmpDir\word\styles.xml", $stylesXml, $utf8NoBom)
[System.IO.File]::WriteAllText("$tmpDir\word\settings.xml", $settingsXml, $utf8NoBom)
[System.IO.File]::WriteAllText("$tmpDir\word\numbering.xml", $numberingXml, $utf8NoBom)
[System.IO.File]::WriteAllText("$tmpDir\word\_rels\document.xml.rels", $relsXml, $utf8NoBom)
[System.IO.File]::WriteAllText("$tmpDir\_rels\.rels", $pkgRels, $utf8NoBom)
[System.IO.File]::WriteAllText("$tmpDir\[Content_Types].xml", $contentTypes, $utf8NoBom)

[System.IO.Compression.ZipFile]::CreateFromDirectory($tmpDir, $outPath)
Remove-Item $tmpDir -Recurse -Force

Write-Host "DOCX created at: $outPath"
(Get-Item $outPath).Length
