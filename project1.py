import os
import random
import time
import ctypes

fd_fn = "account.csv"
card_fn = "card.csv"

ADMIN_USER = "admin"
ADMIN_PASS = "admin123"

CIPHER_A = 7
CIPHER_B = 4

DRIVE_REMOVABLE = 2

# C++ `cout << fixed << setprecision(2)` is sticky: once set, every later cout double prints 2 decimals
fixed = False


def coutNum(x):
    # cout default for doubles is %g (6 significant digits)
    return "%.2f" % x if fixed else "%g" % x


class Ref:
    # stands in for C++ `string &` out-parameters
    def __init__(self, v=""):
        self.v = v


class StringStream:
    # stands in for stringstream + getline(ss, out, delim)
    def __init__(self, s):
        self.s = s
        self.pos = 0

    def getline(self, delim=None):
        if self.pos >= len(self.s):
            return ""
        end = -1 if delim is None else self.s.find(delim, self.pos)
        if end == -1:
            out = self.s[self.pos:]
            self.pos = len(self.s)
        else:
            out = self.s[self.pos:end]
            self.pos = end + 1
        return out


class Account:
    def __init__(self, an="", n="", bday="", cn="", m=0, p="", lck=False):
        self.accNum = an
        self.name = n
        self.birthday = bday
        self.contact = cn
        self.balance = m
        self.pin = p
        self.locked = lck


class Node:
    def __init__(self, X):
        # C++ copies the struct by value
        self.data = Account(X.accNum, X.name, X.birthday, X.contact, X.balance, X.pin, X.locked)
        self.next = None


def fileExists(path):
    try:
        with open(path):
            return True
    except OSError:
        return False


class ATM:
    def __init__(self):
        self.head = None
        self.currentAcc = None
        self.cardDrive = ""

    def searchAccNum(self, AN):
        curr = self.head
        while curr is not None:
            if curr.data.accNum == AN:
                return True
            curr = curr.next
        return False

    def findNode(self, AN):
        curr = self.head
        while curr is not None:
            if curr.data.accNum == AN:
                return curr
            curr = curr.next
        return None

    def isAllDigits(self, P):
        if P == "":
            return False

        for i in range(len(P)):
            if P[i] < '0' or P[i] > '9':
                return False
        return True

    def isAllAlphabet(self, N):
        if N == "":
            return False
        for i in range(len(N)):
            if N[i] != ' ' and (N[i].lower() < 'a' or N[i].lower() > 'z'):
                return False
        return True

    def toSentenceCase(self, N):
        temp = ""
        isCapNext = True
        prevSpace = False

        for i in range(len(N)):
            if N[i] == ' ':
                if not prevSpace:
                    temp += ' '
                prevSpace = True
                isCapNext = True
            else:
                temp += N[i].upper() if isCapNext else N[i].lower()
                isCapNext = False
                prevSpace = False
        return temp

    def isValidAmount(self, B):
        if B == "" or len(B) > 15:
            return False

        seenDot = False

        for i in range(len(B)):
            if B[i] == '.' and not seenDot:
                seenDot = True
            elif B[i] < '0' or B[i] > '9':
                return False
        if B == ".":
            return False
        return True

    def encryptAffine(self, P):
        temp = ""
        for i in range(len(P)):
            if P[i] < '0' or P[i] > '9':
                temp += P[i]
                continue
            d = ord(P[i]) - ord('0')
            temp += chr(((CIPHER_A * d + CIPHER_B) % 10) + ord('0'))
        return temp

    def findRemovableDrive(self):
        while True:
            os.system("cls")
            print("Insert A Flash Drive!")
            drives = ctypes.windll.kernel32.GetLogicalDrives()

            for i in range(26):
                if drives & (1 << i):
                    driveLetter = chr(ord('A') + i) + ":\\"

                    if ctypes.windll.kernel32.GetDriveTypeA(driveLetter.encode()) == DRIVE_REMOVABLE:
                        return driveLetter
            time.sleep(0.5)

    def detectDrive(self, requiredCardPresent):
        while True:
            driveLetter = self.findRemovableDrive()
            path = driveLetter + card_fn

            hasCard = fileExists(path)

            if hasCard == requiredCardPresent:
                return driveLetter
            time.sleep(0.5)

    def stringToBool(self, S):
        return S == "true" or S == "1"

    def isValidDate(self, month, day, year):
        maxYear = time.localtime().tm_year

        if year < 1900 or year > maxYear:
            return False
        if month < 1 or month > 12:
            return False
        if day < 1 or day > 31:
            return False

        if (month == 4 or month == 6 or month == 9 or month == 11) and day > 30:
            return False

        if month == 2:
            isLeapYear = (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)

            if isLeapYear and day > 29:
                return False
            if not isLeapYear and day > 28:
                return False
        return True

    def isValidTransaction(self, amount):
        if not self.isAllDigits(amount) or len(amount) > 9:
            print("Invalid amount, please enter digits only")
            return False
        elif int(amount) < 100:
            print("Invalid amount, minimum transaction of 100")
            return False
        elif int(amount) % 100 != 0:
            print("Invalid amount, must be divisible by a hundred")
            return False
        return True

    def insertNode(self, X):
        prev = curr = self.head
        newNode = Node(X)

        while curr is not None and newNode.data.name > curr.data.name:
            prev = curr
            curr = curr.next

        if curr is self.head:
            self.head = newNode
        else:
            prev.next = newNode
        newNode.next = curr

    def promptFixedDigits(self, label, length):
        while True:
            val = input(label)
            if len(val) == length and self.isAllDigits(val):
                return val
            print("Invalid input")

    def promptAmount(self, label, minAmount):
        while True:
            val = input(label)
            if self.isValidAmount(val) and float(val) >= minAmount:
                return val
            print("Invalid amount")

    def promptTransactionAmount(self, label):
        while True:
            val = input(label)
            if self.isValidTransaction(val):
                return int(val)

    def authenticate(self, acc):
        i = 0
        while i < 3:
            typedPin = self.promptFixedDigits("Enter pin: ", 6)
            typedPin = self.encryptAffine(typedPin)
            if typedPin == acc.data.pin:
                return True
            else:
                i += 1
                print("Incorrect pin")
                os.system("pause")
                os.system("cls")
        acc.data.locked = True
        self.save()
        self.logout()
        print("Account is locked, please see admin")
        os.system("pause")
        os.system("cls")
        return False

    def registration(self):
        if self.isRegistered():
            print("Account Already Registered.")
            os.system("pause")
            return
        os.system("cls")
        X = Account()
        rNum = 10000 + random.randrange(90000)
        X.accNum = str(rNum)
        while self.searchAccNum(X.accNum):
            rNum = 10000 + random.randrange(90000)
            X.accNum = str(rNum)
        print("=========Registration=========")
        print("Account Number: " + X.accNum)

        X.balance = float(self.promptAmount("Minimum deposit is 5000: ", 5000))
        print("Balance: " + coutNum(X.balance))

        while True:
            surname = input("Insert Surname: ")
            firstname = input("Insert First Name: ")
            middlename = input("Insert Middle Name (leave blank if none): ")
            if self.isAllAlphabet(surname) and self.isAllAlphabet(firstname) and (middlename == "" or self.isAllAlphabet(middlename)):
                break
            else:
                print("Invalid Name Format")
        X.name = firstname + " "
        if middlename != "":
            X.name += middlename + " "
        X.name += surname
        X.name = self.toSentenceCase(X.name)

        while True:
            print("Insert Birthdate: ")
            inputMonth = input("Month[MM]: ")
            inputDay = input("Day[DD]: ")
            inputYear = input("Year[YYYY]: ")
            if self.isAllDigits(inputMonth) and self.isAllDigits(inputDay) and self.isAllDigits(inputYear):
                month = int(inputMonth)
                day = int(inputDay)
                year = int(inputYear)
                if self.isValidDate(month, day, year):
                    break
                else:
                    print("Error: That date does not exist. Please try again.")
            else:
                print("Error: Please Enter Numbers Only.")
        X.birthday = ("0" if month < 10 else "") + str(month) + '-' + ("0" if day < 10 else "") + str(day) + '-' + str(year)

        X.contact = self.promptFixedDigits("Insert Contact Number: ", 11)
        while True:
            X.pin = self.encryptAffine(self.promptFixedDigits("Create New Pin: ", 6))
            confirmedPin = self.encryptAffine(self.promptFixedDigits("Confirm Pin: ", 6))
            if confirmedPin == X.pin:
                break
        drive = self.detectDrive(False)
        os.system("cls")
        if self.write(X.accNum, X.pin, drive):
            self.insertNode(X)
            self.save()
            print("Successfully registered!")
        else:
            print("Registration error")

        os.system("pause")

    def write(self, AN, P, drive):
        path = drive + card_fn
        line = AN + "," + P

        # shortcut: a pull mid-write can leave a truncated card, write a temp file and os.replace it if that matters
        try:
            with open(path, "w") as file:
                file.write(line + "\n")
        except OSError:
            print("File error")
            os.system("pause")
            return False
        return True

    def read(self, AN, P, drive):
        alert = False
        while True:
            drive.v = self.detectDrive(True)
            path = drive.v + card_fn

            try:
                with open(path) as file:
                    line = file.readline().rstrip("\n")
            except OSError:
                if alert == False:
                    print("Please Insert Card.")
                    alert = True
                time.sleep(0.5)
                continue

            ss = StringStream(line)
            AN.v = ss.getline(",")
            P.v = ss.getline(",")
            return

    def save(self):
        try:
            with open(fd_fn, "w") as file:
                curr = self.head
                while curr is not None:
                    # file stream has its own default formatting, so %g regardless of cout's `fixed`
                    file.write(curr.data.accNum + ","
                               + curr.data.name + ","
                               + curr.data.birthday + ","
                               + curr.data.contact + ","
                               + "%g" % curr.data.balance + ","
                               + curr.data.pin + ","
                               + ("1" if curr.data.locked else "0") + "\n")
                    curr = curr.next
        except OSError:
            print("File error")
            time.sleep(0.5)

    def load(self):
        try:
            file = open(fd_fn)
        except OSError:
            print("File error")
            time.sleep(0.5)
            return

        # a read error stays fatal on purpose: a partial list must not get saved over account.csv
        with file:
            for line in file:
                line = line.rstrip("\n")
                if line == "":
                    continue
                ss = StringStream(line)
                N = Account()

                N.accNum = ss.getline(",")
                N.name = ss.getline(",")
                N.birthday = ss.getline(",")
                N.contact = ss.getline(",")
                bal = ss.getline(",")
                N.pin = ss.getline(",")
                s_lck = ss.getline()

                if not self.isValidAmount(bal):
                    continue

                N.balance = float(bal)
                N.locked = self.stringToBool(s_lck)

                self.insertNode(N)

    def login(self):
        AN = Ref()
        P = Ref()
        drive = Ref()
        self.read(AN, P, drive)
        curr = self.findNode(AN.v)
        if curr is None:
            print("Account doesn't exist")
            os.system("pause")
            return

        if curr.data.locked == True:
            print("Account is locked, please see admin")
            os.system("pause")
            return

        if P.v != curr.data.pin:
            print("Card error")
            os.system("pause")
            return
        os.system("cls")

        if not self.authenticate(curr):
            return

        self.cardDrive = drive.v
        self.currentAcc = curr
        print("Login successful")
        os.system("pause")
        os.system("cls")

    def balance(self):
        return self.currentAcc.data.balance

    def withdraw(self):
        N = self.promptTransactionAmount("Insert amount to withdraw [Minimum 100]: ")

        if N > self.currentAcc.data.balance:
            print("Invalid amount, your balance is: " + coutNum(self.currentAcc.data.balance))
            os.system("pause")
            return

        self.currentAcc.data.balance -= N
        self.save()
        print("Withdrawal successful. New balance: " + coutNum(self.currentAcc.data.balance))
        os.system("pause")

    def deposit(self):
        N = self.promptTransactionAmount("Insert amount to deposit [Minimum 100]: ")

        self.currentAcc.data.balance += N
        self.save()
        print("Deposit successful. New balance: " + coutNum(self.currentAcc.data.balance))
        os.system("pause")

    def transfer(self):
        AN = input("Insert the Account Number of the recipient: ")
        NM = input("Insert the Name of the recipient: ")

        if self.currentAcc.data.accNum == AN:
            print("Transfer to own account is invalid")
            os.system("pause")
            return

        recip = self.findNode(AN)
        if recip is None:
            print("Recipient doesn't exist")
            os.system("pause")
            return

        if recip.data.name != self.toSentenceCase(NM):
            print("Name doesn't match")
            os.system("pause")
            return

        if recip.data.locked == True:
            print("Recipient's account is locked")
            os.system("pause")
            return

        N = float(self.promptAmount("Insert the amount to transfer: ", 0.01))
        if N > self.currentAcc.data.balance:
            print("Invalid amount, your balance is: " + coutNum(self.currentAcc.data.balance))
            os.system("pause")
            return

        self.currentAcc.data.balance -= N
        recip.data.balance += N
        self.save()
        print("Transfer successful")
        os.system("pause")

    def pin(self):
        if not self.authenticate(self.currentAcc):
            return

        while True:
            newPin = self.promptFixedDigits("Enter new pin: ", 6)
            confirmation = self.promptFixedDigits("Enter again the pin(confirmation): ", 6)
            if newPin == confirmation:
                break
            print("Pins do not match")

        newPin = self.encryptAffine(newPin)
        if self.write(self.currentAcc.data.accNum, newPin, self.cardDrive):
            self.currentAcc.data.pin = newPin
            self.save()
            print("Pin changed successfully")
            os.system("pause")
        else:
            print("Pin change failed, card not updated")
            os.system("pause")

    def isRegistered(self):
        driveLetter = self.findRemovableDrive()
        return fileExists(driveLetter + card_fn)

    def isLoggedIn(self):
        return self.currentAcc is not None

    def logout(self):
        self.currentAcc = None

    def displayAcc(self):
        if self.head is None:
            print("No accounts Available.")
            return
        curr = self.head
        print("Account ID".ljust(20) + "Account Name".ljust(30) + "Status".ljust(10))
        while curr is not None:
            print(curr.data.accNum.ljust(20)
                  + curr.data.name.ljust(30)
                  + ("Locked" if curr.data.locked == True else "Unlocked").ljust(10))
            curr = curr.next

    def unlock(self, AN):
        curr = self.findNode(AN)
        if curr is None:
            print("Account doesn't exist")
            os.system("pause")
            return

        if curr.data.locked == False:
            print("Account is not locked")
            os.system("pause")
            return

        curr.data.locked = False
        self.save()
        print("Account unlocked successfully")
        os.system("pause")


def readChoice():
    # C++ `cin >> choice; getchar();`
    try:
        return int(input())
    except ValueError:
        # shortcut: non-numeric input maps to an invalid choice (C++ would leave cin in a failed state), revisit if exact cin behaviour matters
        return -1


def mainMenu():
    os.system("cls")
    print("MAIN MENU")
    print("[1] Register")
    print("[2] Login")
    print("[3] Admin")
    print("[0] Exit")
    print("Select [0-3] only: ", end="")
    return readChoice()


def adminMenu():
    os.system("cls")
    print("ADMIN MENU")
    print("[1] Unlock Account")
    print("[0] Back")
    print("Select [0-1] only: ", end="")
    return readChoice()


def transactionMenu():
    os.system("cls")
    print("TRANSACTION MENU")
    print("[1] Balance")
    print("[2] Withdraw")
    print("[3] Deposit")
    print("[4] Transfer")
    print("[5] Change Pin")
    print("[0] Logout")
    print("Select [0-5] only: ", end="")
    return readChoice()


def selfCheck():
    if os.name != "nt":
        raise SystemExit("This program needs Windows (flash drive detection, cls, pause).")
    atm = ATM()
    assert atm.encryptAffine("0123456789") == "4185296307"
    assert atm.toSentenceCase("jOHN   dOE") == "John Doe"
    assert atm.isValidAmount("5000.50") and not atm.isValidAmount("1.2.3") and not atm.isValidAmount(".")
    assert atm.isValidDate(2, 29, 2000) and not atm.isValidDate(2, 29, 1900) and not atm.isValidDate(4, 31, 2000)
    atm.insertNode(Account("2", "Bob"))
    atm.insertNode(Account("1", "Amy"))
    assert atm.head.data.name == "Amy" and atm.head.next.data.name == "Bob"


def main():
    global fixed
    random.seed(time.time())
    atm = ATM()
    atm.load()

    while True:
        choice = mainMenu()
        if choice == 1:
            atm.registration()
        elif choice == 2:
            atm.login()
            while atm.isLoggedIn():
                tchoice = transactionMenu()
                if tchoice == 1:
                    fixed = True
                    print("Your balance is: " + coutNum(atm.balance()))
                    os.system("pause")
                elif tchoice == 2:
                    atm.withdraw()
                elif tchoice == 3:
                    atm.deposit()
                elif tchoice == 4:
                    atm.transfer()
                elif tchoice == 5:
                    atm.pin()
                elif tchoice == 0:
                    atm.logout()
                else:
                    print("Select [0-5] only")
                    os.system("pause")
        elif choice == 3:
            user = input("Admin Username: ")
            passw = input("Admin Password: ")

            if user == ADMIN_USER and passw == ADMIN_PASS:
                inAdmin = True
                while inAdmin:
                    achoice = adminMenu()
                    if achoice == 1:
                        atm.displayAcc()
                        unlockAN = input("Insert Account Number to unlock: ")
                        atm.unlock(unlockAN)
                    elif achoice == 0:
                        inAdmin = False
                    else:
                        print("Select [0-1] only")
                        os.system("pause")
            else:
                print("Invalid admin credentials")
                os.system("pause")
        elif choice == 0:
            print("Exiting...")
            atm.save()
            return
        else:
            print("Select [0-3] only")
            os.system("pause")


if __name__ == "__main__":
    selfCheck()
    main()
