import os
import json
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from datetime import datetime
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Transaction, Budget, Bill

def home(request):
    return render(request, 'finance/home.html')

def register(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        email = request.POST['email']
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
            return render(request, 'finance/register.html')
        
        user = User.objects.create_user(username=username, password=password, email=email)
        login(request, user)
        return redirect('dashboard')
    
    return render(request, 'finance/register.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        
        if user:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid credentials')
    
    return render(request, 'finance/login.html')

def logout_view(request):
    logout(request)
    return redirect('home')

@login_required
def dashboard(request):
    today = datetime.now()
    month_start = today.replace(day=1).date()
    
    transactions = Transaction.objects.filter(user=request.user, date__gte=month_start)
    total_income = transactions.filter(type='income').aggregate(Sum('amount'))['amount__sum'] or 0
    total_expense = transactions.filter(type='expense').aggregate(Sum('amount'))['amount__sum'] or 0
    
    current_month = today.strftime('%Y-%m')
    budgets = Budget.objects.filter(user=request.user, month=current_month)
    
    budget_data = []
    for budget in budgets:
        spent = Transaction.objects.filter(
            user=request.user,
            category=budget.category,
            type='expense',
            date__gte=month_start
        ).aggregate(Sum('amount'))['amount__sum'] or 0
        
        budget_data.append({
            'category': budget.category,
            'budget': budget.amount,
            'spent': spent,
            'percentage': min(100, int((spent / budget.amount) * 100)) if budget.amount > 0 else 0
        })
    
    recent = Transaction.objects.filter(user=request.user).order_by('-date')[:5]
    
    context = {
        'total_income': total_income,
        'total_expense': total_expense,
        'balance': total_income - total_expense,
        'budget_data': budget_data,
        'recent_transactions': recent,
    }
    return render(request, 'finance/dashboard.html', context)

@login_required
def transactions(request):
    if request.method == 'POST':
        Transaction.objects.create(
            user=request.user,
            type=request.POST['type'],
            category=request.POST['category'],
            amount=request.POST['amount'],
            description=request.POST['description'],
            date=request.POST.get('date', datetime.now().date())
        )
        messages.success(request, 'Transaction added successfully!')
        return redirect('transactions')
    
    filter_type = request.GET.get('type', 'all')
    transactions_list = Transaction.objects.filter(user=request.user)
    
    if filter_type != 'all':
        transactions_list = transactions_list.filter(type=filter_type)
    
    context = {
        'transactions': transactions_list.order_by('-date'),
        'filter_type': filter_type,
        'categories': ['Food', 'Rent', 'Salary', 'Shopping', 'Transport', 'Entertainment', 'Bills', 'Other']
    }
    return render(request, 'finance/transactions.html', context)

@login_required
def delete_transaction(request, id):
    Transaction.objects.get(id=id, user=request.user).delete()
    messages.success(request, 'Transaction deleted!')
    return redirect('transactions')

@login_required
def set_budget(request):
    if request.method == 'POST':
        current_month = datetime.now().strftime('%Y-%m')
        Budget.objects.update_or_create(
            user=request.user,
            category=request.POST['category'],
            month=current_month,
            defaults={'amount': request.POST['amount']}
        )
        messages.success(request, 'Budget set successfully!')
    return redirect('dashboard')

@login_required
@csrf_exempt
def chatbot(request):
    if request.method == "POST":
        from groq import Groq
        data = json.loads(request.body)
        user_message = data.get("message", "")

        today = datetime.now()
        month_start = today.replace(day=1).date()
        transactions = Transaction.objects.filter(user=request.user, date__gte=month_start)
        total_income = transactions.filter(type='income').aggregate(Sum('amount'))['amount__sum'] or 0
        total_expense = transactions.filter(type='expense').aggregate(Sum('amount'))['amount__sum'] or 0
        balance = total_income - total_expense

        client = Groq(api_key=os.getenv("GROQ_API_KEY"))

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": f"""You are a helpful personal finance assistant.
The user's current month data:
- Total Income: ${total_income}
- Total Expenses: ${total_expense}
- Current Balance: ${balance}
Keep responses concise and friendly."""
                },
                {"role": "user", "content": user_message}
            ]
        )

        reply = response.choices[0].message.content
        return JsonResponse({"reply": reply})

    return JsonResponse({"error": "Invalid request"}, status=400)

@login_required
def analytics(request):
    today = datetime.now()
    month_start = today.replace(day=1).date()

    monthly_data = []
    for i in range(5, -1, -1):
        month = today.month - i
        year = today.year
        if month <= 0:
            month += 12
            year -= 1

        m_start = datetime(year, month, 1).date()
        m_end = datetime(year, month + 1, 1).date() if month < 12 else datetime(year + 1, 1, 1).date()

        income = Transaction.objects.filter(
            user=request.user, type='income', date__gte=m_start, date__lt=m_end
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        expense = Transaction.objects.filter(
            user=request.user, type='expense', date__gte=m_start, date__lt=m_end
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        monthly_data.append({
            'month': datetime(year, month, 1).strftime('%b %Y'),
            'income': float(income),
            'expense': float(expense),
        })

    categories = list(Transaction.objects.filter(
        user=request.user, type='expense', date__gte=month_start
    ).values('category').annotate(total=Sum('amount')).order_by('-total'))

    total_expense = sum(c['total'] for c in categories)
    for c in categories:
        c['total'] = float(c['total'])
        c['percentage'] = round((c['total'] / float(total_expense)) * 100) if total_expense else 0

    context = {
        'monthly_data': monthly_data,
        'categories': categories,
    }
    return render(request, 'finance/analytics.html', context)

@login_required
def bills(request):
    if request.method == 'POST':
        Bill.objects.create(
            user=request.user,
            name=request.POST['name'],
            amount=request.POST['amount'],
            due_date=request.POST['due_date'],
            category=request.POST['category'],
            recurring=request.POST.get('recurring') == 'on'
        )
        messages.success(request, 'Bill added successfully!')
        return redirect('bills')

    today = datetime.now().date()
    all_bills = Bill.objects.filter(user=request.user).order_by('due_date')

    for bill in all_bills:
        days_left = (bill.due_date - today).days
        bill.days_left = days_left
        if bill.is_paid:
            bill.status = 'paid'
        elif days_left < 0:
            bill.status = 'overdue'
        elif days_left <= 3:
            bill.status = 'urgent'
        elif days_left <= 7:
            bill.status = 'soon'
        else:
            bill.status = 'upcoming'

    overdue_count = sum(1 for b in all_bills if b.status == 'overdue')
    soon_count = sum(1 for b in all_bills if b.status in ['urgent', 'soon'])
    paid_count = sum(1 for b in all_bills if b.status == 'paid')

    context = {
        'bills': all_bills,
        'today': today,
        'overdue_count': overdue_count,
        'soon_count': soon_count,
        'paid_count': paid_count,
    }
    return render(request, 'finance/bills.html', context)

@login_required
def mark_bill_paid(request, id):
    bill = Bill.objects.get(id=id, user=request.user)
    bill.is_paid = True
    bill.save()
    messages.success(request, 'Bill marked as paid!')
    return redirect('bills')

@login_required
def delete_bill(request, id):
    Bill.objects.get(id=id, user=request.user).delete()
    messages.success(request, 'Bill deleted!')
    return redirect('bills')