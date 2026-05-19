from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
import json

from .models import Poll, Question, QuestionType, QuestionOption, Answer, Guest


def index(request):
    polls = Poll.objects.filter(status='published').order_by('-created_at')
    return render(request, 'aqserver/index.html', {'polls': polls})


def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')

        if password != password2:
            messages.error(request, 'Пароли не совпадают')
            return render(request, 'aqserver/register.html')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Имя пользователя занято')
            return render(request, 'aqserver/register.html')

        user = User.objects.create_user(username=username, email=email, password=password)
        auth_login(request, user)
        messages.success(request, 'Регистрация успешна!')
        return redirect('index')

    return render(request, 'aqserver/register.html')


def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            auth_login(request, user)
            return redirect('index')
        messages.error(request, 'Неверный логин или пароль')
    return render(request, 'aqserver/login.html')


def user_logout(request):
    auth_logout(request)
    return redirect('index')


@login_required
def create_poll(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            title = data.get('title')
            description = data.get('description', '')
            questions = data.get('questions', [])

            if not title:
                return JsonResponse({'error': 'Введите название'}, status=400)
            if not questions:
                return JsonResponse({'error': 'Добавьте вопросы'}, status=400)

            poll = Poll.objects.create(
                author=request.user,
                title=title,
                description=description,
                status='published'
            )

            for q in questions:
                question = Question.objects.create(
                    poll=poll,
                    question_type_id=int(q['type_id']),
                    text=q['text'],
                    is_required=q.get('is_required', True)
                )
                if q.get('options'):
                    for opt in q['options']:
                        if opt.strip():
                            QuestionOption.objects.create(
                                question=question,
                                text=opt.strip()
                            )

            return JsonResponse({'success': True, 'poll_id': poll.id})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    return render(request, 'aqserver/create_poll.html')


@login_required
def my_polls(request):
    polls = Poll.objects.filter(author=request.user).order_by('-created_at')
    return render(request, 'aqserver/my_polls.html', {'polls': polls})


def take_poll(request, poll_id):
    poll = get_object_or_404(Poll, id=poll_id, status='published')
    return render(request, 'aqserver/take_poll.html', {'poll': poll})


@csrf_exempt
def submit_poll(request, poll_id):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)

            if not request.session.session_key:
                request.session.create()

            guest, _ = Guest.objects.get_or_create(
                poll_id=poll_id,
                session_id=request.session.session_key
            )

            for key, answer in data.get('answers', {}).items():
                if key.startswith('q_'):
                    q_id = int(key.split('_')[1])
                else:
                    q_id = int(key)

                if isinstance(answer, list):
                    answer = ','.join(answer)

                Answer.objects.create(
                    poll_id=poll_id,
                    question_id=q_id,
                    guest=guest,
                    value=str(answer)
                )

            poll = Poll.objects.get(id=poll_id)
            poll.total_responses = Answer.objects.filter(poll=poll).count()
            poll.save()

            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    return JsonResponse({'error': 'Invalid method'}, status=405)


@login_required
def poll_stats(request, poll_id):
    poll = get_object_or_404(Poll, id=poll_id, author=request.user)
    questions = poll.questions.all()

    stats = []
    for q in questions:
        answers = Answer.objects.filter(question=q)
        total = answers.count()
        answer_data = {}
        for a in answers:
            answer_data[a.value] = answer_data.get(a.value, 0) + 1

        for key in answer_data:
            answer_data[key] = {
                'count': answer_data[key],
                'percent': round(answer_data[key] / total * 100, 2) if total > 0 else 0
            }

        stats.append({
            'id': q.id,
            'text': q.text,
            'type': q.question_type.code,
            'total': total,
            'answers': answer_data
        })

    return render(request, 'aqserver/stats.html', {'poll': poll, 'stats': stats})


@login_required
def export_csv(request, poll_id):
    poll = get_object_or_404(Poll, id=poll_id, author=request.user)
    questions = poll.questions.all()

    import csv
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{poll.title}.csv"'

    writer = csv.writer(response)
    writer.writerow(['Вопрос', 'Ответ', 'Дата'])

    for q in questions:
        for a in Answer.objects.filter(question=q):
            writer.writerow([q.text, a.value, a.submitted_at.strftime('%Y-%m-%d %H:%M')])

    return response


@login_required
def delete_poll(request, poll_id):
    if request.method == 'POST':
        Poll.objects.filter(id=poll_id, author=request.user).delete()
        return JsonResponse({'success': True})
    return JsonResponse({'error': 'Invalid method'}, status=405)