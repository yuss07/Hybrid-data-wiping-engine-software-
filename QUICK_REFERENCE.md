# 🔐 SecureWipe Platform - Quick Reference Card

## 🚀 Quick Start (1 Minute)

```bash
pip install -r requirements.txt
python app.py
```

**Access:** http://localhost:5000

---

## 👤 Login Credentials

| Account | Username | Password | Email |
|---------|----------|----------|-------|
| Admin | `admin` | `admin123` | diziavatar@gmail.com |
| New User | [Register] | [Your Password] | [Your Email] |

⚠️ **Change admin password in production!**

---

## 🌐 Key URLs

| Page | URL |
|------|-----|
| Home | `/` |
| Login | `/login` |
| Register | `/register` |
| Dashboard | `/dashboard` |
| Admin Panel | `/admin` |
| About | `/about` |
| Privacy | `/privacy` |
| Standards | `/standards` |
| Wipe History | `/wipe-history` |
| Payment History | `/payment-history` |
| Export Report | `/export-report` |

---

## 💰 Pricing

| Level | Passes | Price |
|-------|--------|-------|
| Quick | 1 | $5.99 |
| Secure | 3 | $9.99 |
| Military | 7 | $14.99 |
| Custom | Variable | $19.99 |

---

## 📊 Features Checklist

### User Features
- [x] Registration & Login
- [x] Personal Dashboard
- [x] File Upload Wiping
- [x] Text Data Wiping
- [x] Wipe History
- [x] Payment History
- [x] PDF Report Export
- [x] Email Notifications

### Admin Features
- [x] User Management
- [x] Payment Tracking
- [x] System Analytics
- [x] Revenue Reports
- [x] Activity Logs
- [x] User Monitoring

### Platform Features
- [x] Multi-Wipe Methods
- [x] Payment Processing
- [x] Email Notifications
- [x] PDF Generation
- [x] ML Analytics
- [x] Admin Controls
- [x] Security Compliance
- [x] Mobile Responsive

---

## 📁 Important Files

| File | Purpose |
|------|---------|
| `app.py` | Main Flask application |
| `requirements.txt` | Python dependencies |
| `QUICKSTART.md` | Quick start guide |
| `DEPLOYMENT.md` | Production deployment |
| `FEATURES.md` | Feature list |
| `README_NEW.md` | Full documentation |

---

## 🔧 Configuration

### Email Setup (Optional)
```bash
export MAIL_PASSWORD="your-gmail-app-password"
python app.py
```

### Environment Variables
```env
MAIL_PASSWORD=your_app_password
SECRET_KEY=your_secret_key
DEBUG=False  # For production
```

---

## 📊 Database

### Tables
| Table | Purpose |
|-------|---------|
| `user` | User accounts |
| `payment` | Payment records |
| `wipe_history` | Wipe operations |
| `chat_message` | Chatbot history |
| `device_analytics` | ML training data |

### Access Database
```bash
sqlite3 instance/secure_wipe.db
.tables
SELECT * FROM user;
```

---

## 🚨 Troubleshooting

### Port Already in Use
```bash
# Windows
netstat -ano | findstr :5000
taskkill /PID <pid> /F

# Linux/Mac
lsof -ti:5000 | xargs kill -9
```

### Module Not Found
```bash
pip install -r requirements.txt
```

### Reset Database
```bash
rm instance/secure_wipe.db
python app.py  # Creates new database
```

### Email Not Working
1. Check MAIL_PASSWORD set
2. Verify Gmail App Password
3. Check internet connection
4. Verify email address

---

## 🎯 Common Tasks

### Create Admin User
```python
from app import app, db, User
with app.app_context():
    admin = User(username='admin2', email='admin@example.com', is_admin=True)
    admin.set_password('secure_password')
    db.session.add(admin)
    db.session.commit()
```

### View All Payments
```bash
sqlite3 instance/secure_wipe.db
SELECT * FROM payment;
```

### Export User Data
Access: `/payment-history` → Export button

### Download Wipe Report
Access: `/dashboard` → Export Report button

---

## 🔐 Security Tips

1. ✅ Change admin password immediately
2. ✅ Use strong SECRET_KEY
3. ✅ Enable HTTPS in production
4. ✅ Configure firewall rules
5. ✅ Regular database backups
6. ✅ Monitor logs regularly
7. ✅ Update dependencies often
8. ✅ Use environment variables

---

## 📱 Test Data

### Test File
```bash
echo "Sensitive data to wipe" > test.txt
```

### Test Text
```
Personal Information
Credit Card: 1234-5678-9012-3456
SSN: 123-45-6789
```

---

## 🌟 Supported Standards

| Standard | Compliance |
|----------|-----------|
| DoD 5220.22-M | ✅ Yes |
| NIST SP 800-88 | ✅ Yes |
| ISO 27001 | ✅ Yes |
| GDPR | ✅ Yes |
| CCPA | ✅ Yes |

---

## 📞 Support Contacts

| Item | Contact |
|------|---------|
| Email | diziavatar@gmail.com |
| Support | 24/7 Available |
| Issues | Contact via email |

---

## 📚 Documentation

| Document | Contents |
|----------|----------|
| QUICKSTART.md | 3-minute setup |
| DEPLOYMENT.md | Production setup |
| FEATURES.md | Feature list |
| README_NEW.md | Full docs |
| IMPLEMENTATION_SUMMARY.md | Implementation details |

---

## ✅ Pre-Launch Checklist

- [ ] Install dependencies
- [ ] Run application
- [ ] Test login
- [ ] Test user registration
- [ ] Perform test wipe
- [ ] Check admin panel
- [ ] View payment history
- [ ] Export PDF report
- [ ] Change admin password
- [ ] Configure email (optional)
- [ ] Review security standards
- [ ] Test on mobile
- [ ] Read documentation

---

## 🎓 Learning Path

**Day 1:** Setup & Basics (30 min)
- Install & run
- Login as admin
- Explore dashboard

**Day 2:** User Features (1 hour)
- Register new account
- Perform wipe operation
- Check history
- Export report

**Day 3:** Admin Features (1 hour)
- Access admin panel
- Manage users
- Track payments
- View analytics

**Day 4:** Configuration (1 hour)
- Setup email
- Configure pricing
- Customize UI
- Deploy preparation

---

## 🚀 One-Click Commands

### Run Application
```bash
python app.py
```

### Verify Installation
```bash
python verify_implementation.py
```

### Migrate Database
```bash
python migrate_db.py
```

### Install Dependencies
```bash
pip install -r requirements.txt
```

---

## 🎉 You're Ready!

Your SecureWipe platform is complete and ready to use.

**Start here:** `python app.py`

**Then visit:** http://localhost:5000

**Questions?** Email: diziavatar@gmail.com

---

**Built for Security, Designed for Success** 🔐

© 2026 SecureWipe Platform
