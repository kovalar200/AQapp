from django.contrib import admin
from .models import Poll, Question, Answer, QuestionType, Guest, QuestionOption

@admin.register(QuestionType)
class QuestionTypeAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'code']

@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'author', 'status', 'created_at', 'total_responses']
    list_filter = ['status', 'created_at']
    search_fields = ['title']

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['id', 'text', 'poll', 'question_type', 'is_required']

@admin.register(QuestionOption)
class QuestionOptionAdmin(admin.ModelAdmin):
    list_display = ['id', 'text', 'question']

@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ['id', 'question', 'value', 'submitted_at']

@admin.register(Guest)
class GuestAdmin(admin.ModelAdmin):
    list_display = ['id', 'session_id', 'poll', 'created_at']