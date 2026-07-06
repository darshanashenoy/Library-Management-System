print("="*50)
print("      Welcome to Central Library")
print("        Library Management System")
print("="*50)
students = []
books = []
def addstudent(students):
    name = input("Enter name of student")
    roll = int(input("Enter roll no of the student"))
    student_class = input("Enter class(Std-Division)")
    students.append({"name":name,"roll":roll,"class":student_class,"books":[]})
    print("Student added successfully!")
def displaystudents(students):
    if students:
      print("Name","Roll no","Class","Books")
    else:
        print("No student found")
        
    for student in students:
        name = student["name"]
        roll = student["roll"]
        std = student["class"]
        books = student["books"]
        print(name,roll,std,books)
def searchstudent(students):
    roll_student=int(input("Enter roll no"))
    check=False
    for student in students:
        name = student["name"]
        roll = student["roll"]
        std = student["class"]
        books = student["books"]
        if roll==roll_student:
           print(name,roll,std,books)
           check= True
           break
    if check==False:
        print("Student not found")
    else:
        print("Student found")
def deletestudent(students):
        check=False
        roll=int(input("Enter roll number to delete"))
        for student in students:
            if student["roll"]==roll:
                students.remove(student)
                check=True
                break
        if check:
            print("Deleted successfully!")
        else:
            print("Student not found")

def addbook(books):
    id = input("Enter Book ID: ")

    check = False

    for book in books:
        if book["id"] == id:
            check = True
            break

    if check:
        print("Book ID already exists!")

    else:
        name = input("Enter Book Name: ")
        author = input("Enter Author Name: ")
        copy=int(input("enter no ofcopies"))
        books.append({"id": id,"name": name,"author": author,"copies":copy })

        print("Book added successfully!")
def searchbook(books):
    book_id=input("Enter book id")
    check=False
    for book in books:
        if book['id']==book_id:
           check=True
           print(book['id'],book['name'],book['author'],book["copies"])
 
           break
    if check:
        print("Book found successfully!")
    else:
        print("Book not found")
def displaybooks(books):
    if books:
        print("Book id\tbook name\tbook author\tcopies")
        for book in books:
            print(book['id'],"\t",book['name'],"\t",book['author'],"\t",book['copies'])
    else:
        print("No books found")
        
def issuebook(students,books):
    check_student=False
    check_book=False
    roll=int(input("Enter student roll"))
    book_id=input("Enter book id")
    for student in students:
        if student['roll']==roll:
            check_student=True
            found_student=student
    for book in books:
        if book['id']==book_id and book['copies']>=1:
             check_book=True
             found_book=book
    if check_student and check_book:
        found_book['copies']=found_book['copies']-1
        found_student['books'].append(book_id)
        print("Book issued successfully")
    if not check_student:
         print("Student not found")
    elif not check_book:
         print("Book not found or no copies available")

def returnbook(students,books):
    check_student=False
    check_book=False
    roll=int(input("Enter student roll"))
    book_id=input("Enter book id")
    for student in students:
        if student['roll']==roll and book_id in student['books']:
             student['books'].remove(book_id)
             check_student=True
             break
            
    for book in books:
        if book['id']==book_id:
            book['copies']+=1
            check_book=True
            break
    if check_student and check_book:
        print("Returned successfully")
    elif not check_student:
        print("Student roll not found or book not found in students name")


            
while True:
    print("""Menu:
            1. Add Student
            2. Add Book
            3. Issue Book
            4. Return Book
            5. Display Students
            6. Display Books
            7. Search Student
            8. Search Book
            9. Delete Student
            10. Exit""")
    choice=int(input("Enter your choice"))
    if choice==1:
        addstudent(students)
    elif choice==2:
        addbook(books)
    elif choice==3:
        issuebook(students,books)
    elif choice==4:
        returnbook(students,books)
    elif choice==5:
        displaystudents(students)
    elif choice==6:
        displaybooks(books)
    elif choice==7:
        searchstudent(students)
    elif choice ==8:
        searchbook(books)
    elif choice==9:
        deletestudent(students)
    elif choice==10:
        print("Thank you!")
        break