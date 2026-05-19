import json
import csv
import io
from django.db import transaction
from .models import Poll, Question, Answer, Guest, QuestionOption, QuestionType


def create_poll(author, title, description, questions_data):
    """Создание нового опроса автором"""
    print("create_poll вызван")  # Отладка
    print("author:", author)
    print("title:", title)
    print("questions_data:", questions_data)

    with transaction.atomic():
        poll = Poll.objects.create(
            author=author,
            title=title,
            description=description,
            status='draft'
        )
        print(f"Опрос создан с id={poll.id}")

        for idx, q_data in enumerate(questions_data):
            print(f"Обработка вопроса {idx}: {q_data}")

            # Получаем тип вопроса
            question_type_id = int(q_data['type_id'])
            question_type = QuestionType.objects.get(id=question_type_id)

            question = Question.objects.create(
                poll=poll,
                question_type=question_type,
                text=q_data['text'],
                sort_order=idx,
                is_required=q_data.get('is_required', True)
            )
            print(f"Вопрос создан с id={question.id}")

            # Создание вариантов ответов
            if q_data.get('options'):
                for opt_idx, opt_text in enumerate(q_data['options']):
                    if opt_text.strip():
                        QuestionOption.objects.create(
                            question=question,
                            text=opt_text.strip(),
                            sort_order=opt_idx
                        )
                        print(f"Вариант ответа создан: {opt_text}")

    return poll


def save_answers(poll_id, guest_session, answers_data, ip_address=None):
    """Сохранение ответов респондента"""
    poll = Poll.objects.get(id=poll_id)
    guest, created = Guest.objects.get_or_create(
        poll=poll,
        session_id=guest_session,
        defaults={'ip_address': ip_address}
    )
    saved_count = 0
    for key, value in answers_data.items():
        if key.startswith('question_'):
            q_id = int(key.split('_')[1])
        else:
            q_id = int(key)

        if isinstance(value, list):
            value = ','.join(value)

        Answer.objects.create(
            poll=poll,
            question_id=q_id,
            guest=guest,
            value=str(value)
        )
        saved_count += 1

    poll.total_responses = Answer.objects.filter(poll=poll).count()
    poll.save()
    return saved_count


def generate_report(poll_id, format_code='pdf'):
    """Формирование отчёта по собранным ответам"""
    poll = Poll.objects.get(id=poll_id)
    questions = poll.questions.all()

    report_data = {
        'poll_title': poll.title,
        'poll_description': poll.description,
        'total_responses': poll.total_responses,
        'created_at': poll.created_at.strftime('%d.%m.%Y'),
        'questions': []
    }

    for question in questions:
        answers = Answer.objects.filter(question=question)
        stats = {}
        for answer in answers:
            stats[answer.value] = stats.get(answer.value, 0) + 1

        total = len(answers)
        stats_with_percent = {}
        for key, count in stats.items():
            percent = round(count / total * 100, 2) if total > 0 else 0
            stats_with_percent[key] = {'count': count, 'percent': percent}

        report_data['questions'].append({
            'text': question.text,
            'type': question.question_type.code,
            'total_answers': total,
            'statistics': stats_with_percent
        })

    if format_code == 'json':
        return json.dumps(report_data, ensure_ascii=False, indent=2)
    elif format_code == 'csv':
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Вопрос', 'Вариант ответа', 'Количество', 'Процент'])
        for q in report_data['questions']:
            for option, data in q['statistics'].items():
                writer.writerow([q['text'], option, data['count'], f"{data['percent']}%"])
            writer.writerow([])
        return output.getvalue()
    else:
        return json.dumps(report_data, ensure_ascii=False, indent=2)


def get_user_polls(user_id):
    """Получение списка всех опросов пользователя"""
    return Poll.objects.filter(author_id=user_id).order_by('-created_at')