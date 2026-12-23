"""The sound check of new lines (server/peripato/voicecheck.py) and what the packager does with it: speak again, keep
the good take, stop before publishing. No recogniser or voice engine runs: both are stood in for here."""
import contextlib, hashlib, http.server, importlib.util, io, json, os, pathlib, shutil, sys, tempfile, threading, unittest, wave
from unittest import mock

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'server'), str(ROOT / 'studio' / 'tools')]
import lesson as lessontool  # noqa: E402
from peripato import package as P, resynth as RS, voicecheck as C, voices as V  # noqa: E402

SR = P.SR
VOICES = {'peri': {'engine': 'ming', 'voice': 'v01'}, 'pato': {'engine': 'voxcpm2', 'voice': 'v08'}}


def tone(sec, fade=0.1, level=0.2):
    x = level * np.sin(2 * np.pi * 220 * np.arange(int(sec * SR)) / SR)
    if fade:
        n = int(fade * SR)
        x[-n:] *= np.linspace(1, 0, n) ** 3
    return x


def hush(sec):
    return np.zeros(int(sec * SR))


class Cuts(unittest.TestCase):
    """Speech that is loud until it stops was cut; speech that fades out first was not."""

    def cuts(self, *parts):
        return C.cuts(np.concatenate(parts), SR)

    def test_a_line_that_stops_loud(self):
        self.assertEqual(self.cuts(tone(1.0, fade=0)), [1.0])
        self.assertEqual(self.cuts(tone(1.0)), [])

    def test_a_piece_that_stops_loud_in_the_middle(self):
        self.assertEqual(self.cuts(tone(1.0, fade=0), hush(0.2), tone(1.0)), [1.0])
        self.assertEqual(self.cuts(tone(1.0), hush(0.2), tone(1.0)), [])
        self.assertEqual(self.cuts(tone(1.0, fade=0), hush(0.2), tone(1.0, fade=0)), [1.0, 2.2])

    def test_the_silence_counts_from_40_ms(self):
        self.assertEqual(self.cuts(tone(1.0, fade=0), hush(0.05), tone(1.0)), [1.0])
        self.assertEqual(self.cuts(tone(1.0, fade=0), hush(0.03), tone(1.0)), [])     # a stop consonant

    def test_a_sharp_end_before_trailing_silence_is_how_a_voice_ends(self):
        self.assertEqual(self.cuts(tone(1.0, fade=0), hush(0.1)), [])
        self.assertEqual(self.cuts(tone(1.0, fade=0), hush(0.1), np.full(200, 20 / 32768)), [])   # and a faint click

    def test_the_level_is_the_lines_own_and_the_limit_is_20_db(self):
        for level in (0.01, 0.2, 0.9):
            self.assertEqual(self.cuts(tone(1.0, fade=0, level=level)), [1.0])
        for db, cut in ((-18, [1.05]), (-22, [])):
            self.assertEqual(self.cuts(tone(1.0, fade=0), tone(0.05, fade=0, level=0.2 * 10 ** (db / 20))), cut, db)

    def test_room_tone_is_no_digital_silence(self):
        for size, cut in ((8, [1.03]), (9, [])):
            self.assertEqual(self.cuts(tone(1.03, fade=0), np.full(SR // 5, size / 32768), tone(1.0)), cut, size)

    def test_silence_and_nothing(self):
        self.assertEqual(self.cuts(hush(1)), [])
        self.assertEqual(self.cuts(hush(0)), [])


def kinds(say, *heard):
    return sorted({p['kind'] for p in C.compare(say, heard)})


class SameSound(unittest.TestCase):
    """Two spellings of what was said are no problem."""

    def same(self, say, *heard):
        for h in heard:
            self.assertEqual(C.compare(say, [h, h]), [], h)

    def test_numbers(self):
        self.same('사과 3개와 배 12개', '사과 세 개와 배 열두 개', '사과 3개와 배 12개', '사과 세개와 배 십이개')
        self.same('장면 한 개와 하나', '장면 1개와 1')
        self.same('네 군데를 봅니다', '4군데를 봅니다', '4 군데를 봅니다')
        self.same('천이백삼십사 명', '1234명', '1,234명')
        self.same('0.91초입니다', '영점구일초입니다', '공점구일 초입니다')
        self.same('2016년', '이천십육년', '이천 십육 년')
        self.same('버전 파이브', '버전 5')
        self.same('알티엑스 삼공구공', 'RTX 3090')
        self.same('만 명이 왔다', '1만 명이 왔다')
        self.same('스무 살', '20살')
        self.same('십만 원과 삼억 원', '10만 원과 3억 원', '100,000원과 300,000,000원')

    def test_letters_and_units(self):
        self.same('에스에프엠으로 풉니다', 'SfM으로 풉니다', 'SFM으로 풉니다')
        self.same('길이는 5센티미터', '길이는 5cm', '길이는 오 센티미터')
        self.same('0.5미터입니다', '0.5m입니다')
        self.same('53%입니다', '53퍼센트입니다', '오십삼 퍼센트입니다')
        self.same('씨 플러스 플러스', 'C++')
        self.same('무게는 10킬로그램입니다', '무게는 10 kg입니다', '무게는 10kg입니다')
        self.same('버전 1.2.3', '버전 일점이점삼')
        self.same('오차는 3.36센티로 줄었다', '오차는 3.36cm로 줄었다')
        self.same('메모리 팔 기가', '메모리 8GB', '메모리 8기가')
        self.same('미프너프 쓰리 식스티는', '미프너프 360는')

    def test_homophones(self):
        self.same('일을 맡는 사람의 값', '일을 맞는 사람에 갑')
        self.same('공리 밖입니다', '공리 바낍니다')
        self.same('둘의 합의', '둘의 하비')
        self.same('3일짜리 전략', '3일자리 전략')
        self.same('짧은 평균회귀는 매일', '짧은 평균에기는 매일', '짧은 평균의기는 매일')

    def test_english_words_are_not_judged(self):
        self.same('청크 크기는 손실로 정합니다', 'Chunk 크기는 손실로 정합니다')
        self.same('트랜스포머를 씁니다', 'Transformer를 씁니다')
        self.same('에이피아이를 부릅니다', 'API를 부릅니다')
        self.same('3D 지도와 2D 지도', '쓰리디 지도와 투디 지도', '3D 지도와 2B 지도')
        self.same('2022년 브이엘맵스는', '2022년 VLMaps는')
        self.same('표 6의 ablation이 말해 줍니다', '표 6의 아블레이션이 말해 줍니다')

    def test_one_recogniser_alone_does_not_count(self):
        say = '루프 클로저를 더했는데 하나는 고전식입니다'
        self.assertEqual(kinds(say, say, '루프 하나는 고전식입니다'), [])
        self.assertEqual(kinds('316개를 모았다', '316개를 모았다', '306개를 모았다'), [])

    def test_one_that_misses_a_word_and_one_that_mishears_a_letter_of_it_do_not_count(self):
        self.assertEqual(kinds('나는 바다로 간다', '나는 로 간다', '나는 구다로 간다'), [])

    def test_two_that_err_at_different_places_do_not_count(self):
        self.assertEqual(kinds('하나를 고르고 나서 다음을 봅니다', '고르고 나서 다음을 봅니다', '하나를 고르고 나서 봅니다'), [])


class Pronounced(unittest.TestCase):
    """The rules behind sound(), held against words and how they are said (standard pronunciation, 표준발음법)."""

    def same(self, pairs):
        for p in pairs.split():
            a, b = p.split('=')
            with self.subTest(p):
                self.assertEqual(C.sound(a), C.sound(b))
                self.assertEqual(len(C.sound(a)), len(a))

    def test_vowels(self):
        self.same('개=게 얘=예 왜=웨 외=웨 둬=더 의=에 한계=한개 폐=페')
        self.assertNotEqual(C.sound('예'), C.sound('에'))

    def test_final_consonants(self):
        self.same('밖=박 넋=넉 닭=닥 부엌=부억 앉=안 많=만 삶=삼 넓=널 곬=골 핥=할 싫=실 없=업 읊=읍 앞=압 옷=옫 있=읻 낮=낟 꽃=꼳 밭=받 좋=조')

    def test_a_final_consonant_moves_to_the_vowel_after_it(self):
        self.same('국이=구기 밖을=바끌 넋이=넉시 안에=아네 앉아=안자 많아=마나 곧이=고디 물이=무리 닭을=달글 삶이=살미 넓은=널븐 곬이=골시 '
                  '핥은=할튼 읊은=을픈 싫은=시른 밤에=바메 입이=이비 없이=업시 옷이=오시 있어=이써 낮에=나제 꽃이=꼬치 부엌에=부어케 밭에=바테 '
                  '앞에=아페 좋은=조은')
        self.assertNotEqual(C.sound('강이'), C.sound('가이'))       # ㅇ stays

    def test_a_final_t_sound_is_lost_only_in_front_of_a_tense_consonant(self):
        self.same('셋뿐=세뿐 옷까지=오까지 맛있다=마싣다')
        for a, b in (('셋만', '세만'), ('옷도', '오도'), ('산까지', '사까지')):
            self.assertNotEqual(C.sound(a), C.sound(b), a)
        self.assertEqual(C.sound('가산강'), '가산강')

    def test_near_sounds(self):
        for p in '까=가 따=다 빠=바 싸=사 짜=자'.split():
            self.assertEqual(C.jamo(p[0]), C.jamo(p[2]), p)
        self.assertNotEqual(C.jamo('초'), C.jamo('조'))
        self.assertEqual((C.alike(C.sound('회귀'), '에기'), C.alike('에기', C.sound('회귀'))), (1, 1))
        self.assertLess(C.alike('회귀', '사과'), C.UNLIKE)


class Syllables(unittest.TestCase):
    def test_as_the_glossaries_say_them(self):
        for n, words in ((1, 'gan line show'), (1.5, 'map bit team mean'), (2, 'chunk loss slam ros token batch max'),
                         (2.5, 'backbone data rate value'), (3, 'encoder attention diffusion test radio'), (4.5, 'vlmaps'),
                         (5, 'transformer'), (5.5, 'imagenet')):
            for w in words.split():
                self.assertEqual(C.syllables(w), n, w)

    def test_a_word_and_letters_written_together(self):
        self.assertEqual(kinds('스트림브이지지티를 씁니다', 'StreamVGGT를 씁니다', 'StreamVGGT를 씁니다'), [])


class Numbers(unittest.TestCase):
    """The ways a written number is said."""

    def test_sino_korean(self):
        for n, said in ((0, '영'), (10, '십'), (21, '이십일'), (110, '백십'), (1000, '천'), (1111, '천백십일'), (2020, '이천이십'),
                        (10 ** 4, '만'), (10 ** 5, '십만'), (21 * 10 ** 4, '이십일만'), (12 * 10 ** 4 + 5, '십이만오'),
                        (10 ** 8, '일억'), (10 ** 8 + 10 ** 4, '일억만'), (3 * 10 ** 12, '삼조')):
            self.assertEqual(C.sino(n), said, n)

    def test_other_ways(self):
        def ways(n):
            return C.number_readings(n)
        for n, some in (('12', '십이 일십이 열둘 열두 일이'), ('20', '이십 스물 스무'), ('5', '오 다섯 파이브'), ('10', '십 열 텐'),
                        ('99', '구십구 아흔아홉'), ('110', '백십 일백십 원텐'), ('360', '삼백육십 쓰리식스티 삼육공'), ('60', '식스티'),
                        ('990', '나인나인티'), ('0.5', '영점오 공점오'), ('1.05', '일점영오')):
            self.assertLessEqual(set(some.split()), set(ways(n)), n)
        self.assertEqual([w for w in ways('2') + ways('30') if w.startswith('일')], [])
        self.assertEqual(ways('1').count('일'), 1)
        self.assertNotIn('일일', ways('1'))
        self.assertEqual(ways('100')[:2], ['백', '일백'])
        self.assertEqual(ways('11'), ['십일', '일십일', '열하나', '열한', '일일'])
        self.assertEqual(ways('200'), ['이백', '이영영', '이공공'])      # no 투 나인티
        self.assertEqual(len(ways('0')), 3)                     # 영, 제로, 공
        self.assertEqual(len(ways('1000')), 4)                  # 천, 일천, 일영영영, 일공공공
        self.assertEqual(ways('1' * 16)[0], C.sino(int('1' * 16)))
        self.assertEqual(ways('1' * 17), ['일' * 17])           # an id: read digit by digit


class OtherSound(unittest.TestCase):
    def test_from_two_letters_missing_and_three_added(self):
        say = '가나다라마바사아자차카타파하'
        for heard, found in (('가나다라마아자차카타파하', ['missing']), ('가나다라마바아자차카타파하', []),
                             ('가나다라마바사구누두아자차카타파하', ['extra']), ('가나다라마바사구누아자차카타파하', [])):
            self.assertEqual(kinds(say, heard, heard), found, heard)
        self.assertEqual(kinds('사과 20개', '사과 개', '사과 개'), ['missing'])

    def test_a_word_is_other_from_two_letters(self):
        self.assertEqual(kinds('나는 바다로 간다', '나는 고구로 간다', '나는 고구로 간다'), ['word'])
        self.assertEqual(kinds('나는 바다로 간다', '나는 구다로 간다', '나는 구다로 간다'), [])

    def test_added_at_almost_the_same_place_is_added(self):
        say = '가나다라마바사아자차카타파하'
        self.assertEqual(kinds(say, '가나다라마구누두바사아자차카타파하', '가나다라마바사구누두아자차카타파하'), ['extra'])
        self.assertEqual(kinds(say, '가나구누두다라마바사아자차카타파하', '가나다라마바사아자차카구누두타파하'), [])

    def test_a_long_line(self):
        words = '이 가는 데 하고 나니 그 말이 다시 나와서 하나 더 보고 가는 길이 이어지는데 '
        say = words * 5 + '팩터 316개를 모았다 ' + words * 3
        heard = say.replace('316', '306')
        found = C.compare(say, [heard, heard])
        self.assertEqual([(p['kind'], p['say'], p['heard']) for p in found],
                         [('number', '는데팩터[삼백십육]개를모았', ['는데팩터[삼백육]개를모았'] * 2)])

    def test_two_errors_in_a_long_line_stay_apart(self):
        words = '이 가는 데 하고 나니 그 말이 다시 나와서 하나 더 보고 가는 길이 이어지는데 '
        say = words * 5 + '바다로 가는데 토끼가 ' + words * 3        # between them only letters that are all over the line
        heard = say.replace('바다로', '구숙히').replace('토끼가', '우산의')
        self.assertEqual([p['say'] for p in C.compare(say, [heard] * 2)], ['어지는데[바다로]가는데토', '로가는데[토끼가]이가는데'])

    def test_one_of_two_like_words_left_out(self):
        self.assertEqual(kinds('값을 하나씩 하나씩 넣습니다', '값을 하나씩 넣습니다', '값을 하나씩 넷습니다'), ['missing'])
        self.assertEqual(kinds('네. 대신 이 기록이 촘촘합니다', '네. 이 기록이 촘촘합니다', '네 이 기록이 촘촘합니다'), ['missing'])
        # the first lacks the later one, the second the earlier one (and mishears the letter before it)
        self.assertEqual(kinds('이제 값을 하나씩 하나씩 넣어', '이제 값을 하나씩 넣어', '이제 값슬 하나씩 넣어'), ['missing'])
        for a in ('플러스 폴러스 씨입니다', '폴러스 플러스 씨입니다'):
            self.assertEqual(kinds('씨 플러스 플러스 플러스 씨입니다', '씨 ' + a, '씨 플러스 플러스 씨입니다'), ['missing'], a)

    def test_words_left_out_beside_an_english_word(self):
        for say, heard in (('트랜스포머 인코더를 씁니다', 'Transformer를 씁니다'),
                           ('이것은 트랜스포머 때문이 아니라 데이터 때문입니다', '이것은 Transformer 데이터 때문입니다'),
                           ('백본은 절대 바꾸지 않습니다', 'backbone 바꾸지 않습니다'), ('새 슬램 지도를 봅니다', '새 SLAM을 봅니다')):
            self.assertIn('missing', kinds(say, heard, heard), say)
        self.assertEqual(kinds('Transformer를 씁니다', '트랜스포머 인코더를 씁니다', '트랜스포머 인코더를 씁니다'), ['extra'])

    def test_words_said_twice_whichever_the_recognisers_take_for_the_added_ones(self):
        say = '중력이 샌 흔적이 그대로 남았잖아요'
        for a, b in (('중력이 센 흔적이 중력이 센 흔적이 그대로 남았잖아요',) * 2,
                     ('중녁이 센 흔적이 중력이 센 흔적이 그대로 남았잖아요', '중력이 센 흔적이 중력이 센 흔저기네 그대로 남았잖아요')):
            self.assertIn('extra', kinds(say, a, b))
            self.assertIn('extra', kinds(say, b, a))

    def test_words_left_out(self):
        say = '루프 클로저를 더했는데 하나는 고전식입니다'
        self.assertIn('missing', kinds(say, '루프 하나는 고전식입니다', '룩 하나는 고전식입니다'))
        self.assertIn('missing', kinds('실내 0.5미터입니다', '실내 0.5미터', '실내 0.5m'))
        self.assertIn('missing', kinds(say, '', ''))

    def test_the_recognisers_miss_the_same_place_each_in_its_own_way(self):
        say = '식으로는 질량 곱하기 회전입니다'
        other, out = '식으로는 질량 무투구 회전입니다', '식으로는 질량 회전입니다'
        self.assertEqual((kinds(say, other, out), kinds(say, out, other)), (['missing'], ['missing']))
        self.assertEqual(kinds('기준 3초 기다립니다', '기준 조금 기다립니다', '기준 4초 기다립니다'), ['number'])
        self.assertEqual(kinds(say, other, say), [])

    def test_words_said_again(self):
        self.assertIn('extra', kinds('약 39퍼센트 일주일 벌었다', '약 39퍼센트입니다 약 39 일주일 벌었다',
                                     '약 39%입니다 약 삼 일주일 벌었다'))

    def test_the_other_number(self):
        self.assertIn('number', kinds('팩터 316개를 모았다', '팩터 306개를 모았다', '팩터 삼백육개를 모았다'))
        self.assertIn('number', kinds('4편은 백테스트', '이 편은 백테스트', '2편은 백테스트'))
        self.assertIn('number', kinds('2호 로봇이', '25 로봇이', '이오 로봇이'))      # a faint ㅎ counts in a number
        self.assertIn('number', kinds('0개 실행', '번개 실행', '번개 실행'))
        self.assertIn('number', kinds('버전 1.2.3', '버전 1.23', '버전 1.23'))

    def test_a_minus(self):
        self.assertEqual(kinds('값은 -5입니다', '값은 마이너스 5입니다', '값은 -5입니다'), [])
        self.assertEqual(kinds('값은 마이너스 5입니다', '값은 −5입니다', '값은 -5입니다'), [])
        self.assertIn('missing', kinds('값은 -5입니다', '값은 5입니다', '값은 5입니다'))
        self.assertEqual(kinds('2-3장', '이 삼장', '2-3장'), [])

    def test_a_number_written_in_hangul(self):
        for heard in (('세 번째 방법입니다',) * 2, ('3번째 방법입니다', '세 번째 방법입니다'), ('세번째 방법입니다', '세 번째 방법입니다')):
            self.assertEqual(kinds('두 번째 방법입니다', *heard), ['number'], heard)
        for say, other in (('셋째, 설정입니다', '둘째, 설정입니다'), ('위치를 둘로 나눕니다', '위치를 셋으로 나눕니다'), ('수백 번', '수천 번'),
                           ('백 번 돌립니다', '천 번 돌립니다'), ('삼 단계입니다', '사 단계입니다'), ('서너 개', '두세 개'),
                           ('곳은 셋뿐입니다', '곳은 둘뿐입니다')):
            self.assertIn('number', kinds(say, other, other), say)
        self.assertEqual(kinds('사과 열두 개를', '사과 열세 개를', '사과 열세개를'), ['number'])
        self.assertEqual(kinds('보는 곳은 셋뿐입니다', '보는 곳은 세 뿐입니다', '보는 곳은 셋뿐입니다'), [])
        self.assertEqual(kinds('이미지 열 장이 한계였습니다', '이미지 10장이 한 개였습니다', '이미지 열 장이 한계였습니다'), [])
        self.assertEqual(kinds('이유는 넷 가운데', '이유는 내 가운데', '이유는 내 가운데'), [])        # and no other number
        self.assertEqual(kinds('사과 열두 개를', '사과 열 개를', '사과 열 개를'), ['number'])
        self.assertEqual(kinds('지난 편의 이야기', '지난 편이 이야기', '지난 편이 이야기'), [])     # one letter, no number

    def test_a_number_written_in_hangul_with_an_ending(self):
        # every ending the scripts up to 2026-12-23 write onto such a number, and a few more
        for say, other in (('순서는 셋입니다', '순서는 넷입니다'), ('답은 하나입니다', '답은 둘입니다'), ('방법은 둘이었습니다', '방법은 셋이었습니다'),
                           ('까닭은 하나였습니다', '까닭은 둘이었습니다'), ('까닭은 셋이겠네요', '까닭은 넷이겠네요'), ('그럼 셋이나요', '그럼 넷이나요'),
                           ('답은 하나여야겠네요', '답은 둘이어야겠네요'), ('하나짜리인지', '셋짜리인지'), ('값은 다섯뿐이면', '값은 여섯뿐이면'),
                           ('카드 다섯을 봅니다', '카드 여섯을 봅니다'), ('일곱은 남습니다', '여덟은 남습니다'), ('여섯으로 나눕니다', '다섯으로 나눕니다'),
                           ('일곱이면 됩니다', '여덟이면 됩니다'), ('모두 아홉입니다', '모두 열입니다'), ('모두 열입니다', '모두 아홉입니다'),
                           ('다섯째로 봅니다', '여섯째로 봅니다'), ('모두 열둘입니다', '모두 열셋입니다'), ('모두 스물하나였습니다', '모두 스물둘이었습니다'),
                           ('셋보다는 많다', '넷보다는 많다'), ('셋이거든요', '넷이거든요')):
            for x, y in ((say, other), (other, say)):
                self.assertEqual(kinds(x, y, y), ['number'], (x, y))
                self.assertEqual(kinds(x, x, y), [], (x, y))        # one recogniser alone
        for say, *heard in (('순서는 셋입니다', '순서는 3입니다', '순서는 셋 입니다'), ('카드 다섯을 봅니다', '카드 5를 봅니다', '카드 다섯 을 봅니다'),
                            ('모두 열둘입니다', '모두 12입니다', '모두 열 둘입니다'),
                            ('순서는 셋입니다', '순서는 세집니다', '순서는 세집니다'),                    # mumbled, and no other number
                            ('넷블래드의 값', '넷플래드의 값', '넷플래드의 값'), ('벽을 둘러싼 길', '벽을 둘러산 길', '벽을 둘러산 길'),   # words, no numbers
                            ('문이 열립니다', '문이 열닙니다', '문이 열닙니다'), ('문을 열어서 봅니다', '문을 열러서 봅니다', '문을 열러서 봅니다')):
            self.assertEqual(kinds(say, *heard), [], say)

    def test_another_number_that_one_recogniser_writes_in_hangul(self):
        for say, *heard in (('오차가 10% 미만', '오차가 20% 미만', '오차가 이십 퍼센트 미만'), ('100장을 봅니다', '800장을 봅니다', '팔백 장을 봅니다'),
                            ('2015년에 나왔다', '2035년에 나왔다', '이천삼십오년에 나왔다'), ('약 30초', '약 38초', '약 삼십팔 초'),
                            ('점 500개', '점 507개', '점 오백칠 개'), ('3층에 있다', '13층에 있다', '십삼층에 있다'), ('5 미만', '55 미만', '오오 미만')):
            self.assertEqual(kinds(say, *heard), ['number'], say)
            self.assertEqual(kinds(say, *heard[::-1]), ['number'], say)
            self.assertEqual(kinds(say, heard[1], heard[1]), ['number'], say)

    def test_a_longer_number_in_the_script_written_in_hangul(self):
        for say, *heard in (('이백 장이면 됩니다', '300장이면 됩니다', '삼백 장이면 됩니다'), ('육십 미터를 갑니다', '70미터를 갑니다', '칠십 미터를 갑니다'),
                            ('육십 미터의 길', '60리터의 길', '육십 리터의 길'), ('육십미터를 갑니다', '육십리터를 갑니다', '육십 리터를 갑니다'),
                            ('이십 퍼센트 줄었다', '30% 줄었다', '삼십 퍼센트 줄었다'), ('백구십구 개가 모두', '백구십육 개가 모두', '196개가 모두')):
            self.assertEqual(kinds(say, *heard), ['number'], say)
        self.assertEqual(kinds('이백 층에 있다', '이백삼층에 있다', '이백삼층에 있다'), ['number'])
        for say, *heard in (('이백 장이면 됩니다', '200장이면 됩니다', '이백 장이면 됩니다'), ('육십 미터를 갑니다', '60m를 갑니다', '육십미터를 갑니다'),
                            ('만일 그렇다면', '만약 그렇다면', '만약 그렇다면'), ('만일 그렇다면', '만이 그렇다면', '만이 그렇다면'), ('육십 초기 값', '육십 기 값', '육십 기 값'),
                            ('파란 미터 표시', '파란 리터 표시', '파란 리터 표시'), ('미터 표시', '리터 표시', '리터 표시')):    # no number, no unit
            self.assertEqual(kinds(say, *heard), [], say)

    def test_a_letter_put_in_that_is_no_numeral_or_not_in_a_number_does_not_count(self):
        self.assertEqual(kinds('2 미만', '이가 미만', '이가 미만'), [])
        self.assertEqual(kinds('여기 저기를 봅니다', '여기 이 저기를 봅니다', '여기 이 저기를 봅니다'), [])

    def test_a_one_is_silent_only_in_front_of_a_unit_of_ten(self):
        self.assertIn('number', kinds('기준 1초 기다립니다', '기준 초 기다립니다', '기준 초 기다립니다'))
        self.assertEqual(kinds('약 1만개', '약 만개', '약 만개'), [])

    def test_the_place_is_the_same_when_the_recognisers_write_a_word_before_it_in_other_ways(self):
        # the first writes the letters out, the second does not: its text is five letters shorter up to the error
        say = 'PPO와 SfM을 100번 돌려서 316개를 모았다'
        self.assertIn('number', kinds(say, '피피오와 에스에프엠을 백 번 돌려서 306개를 모았다', 'PPO와 SfM을 일백 번 돌려서 306개를 모았다'))
        say = 'PPO와 SfM을 100번 돌리고 루프 클로저를 더한다'
        self.assertIn('missing', kinds(say, '피피오와 에스에프엠을 백 번 돌리고 루프 더한다', 'PPO와 SfM을 일백 번 돌리고 루프 더한다'))

    def test_the_other_unit(self):
        self.assertIn('number', kinds('높이 63미터', '높이 63리터', '높이 63리터'))
        self.assertIn('number', kinds('약 3초입니다', '약 3조입니다', '약 3조입니다'))

    def test_the_other_word(self):
        self.assertIn('word', kinds('이 시그마 위로', '이 스테스 위로', '이 스테스 위로'))

    def test_a_greek_letter_is_held_against_its_name(self):
        self.assertEqual(kinds('폭은 2σ', '폭은 이 시그마', '폭은 2시그마'), [])
        self.assertTrue(kinds('폭은 2σ', '폭은 이 에스', '폭은 이세'))

    def test_the_report_shows_the_place(self):
        p = C.compare('팩터 316개를 모았다', ['팩터 306개를 모았다'] * 2)
        self.assertEqual([(x['kind'], len(x['heard'])) for x in p], [('number', 2)])
        self.assertEqual((p[0]['say'], p[0]['heard'][0]), ('팩터[삼백십육]개를모았', '팩터[삼백육]개를모았'))
        for say, heard, shown in (
                ('하나를 고르고 나서 다음을 봅니다', '고르고 나서 다음을 봅니다', ('[하나를]고르고나', '[]고르고나')),
                ('고르고 나서 봅니다', '고르고 나서', ('르고나서[봅니다]', '르고나서[]')),
                ('이 시그마 위로 간다', '이 스테스 위로 간다', ('이[시그마]위로간다', '이[스테스]위로간다')),
                ('모은 팩터 개를 본다', '모은 팩터 3개를 본다', ('모은팩[터개]를본다', '모은팩[터삼개]를본다')),
                ('하나씩 하나씩 넣습니다', '하나씩 넣습니다', ('[하나씩하나씩]넣습니다', '[하나씩]넣습니다')),
                ('하나씩 하나씩', '하나씩', ('[하나씩하나씩]', '[하나씩]')),
                ('값을 하나씩 하나씩 넣어', '값을 하나씩 넣어', ('값을[하나씩하나씩]넣어', '값을[하나씩]넣어')),
                ('지도를 봅니다', '지도를 지도를 봅니다', ('[지도를]봅니다', '[지도를지도를]봅니다'))):
            p = C.compare(say, [heard] * 2)
            self.assertEqual((p[0]['say'], p[0]['heard'][0]), shown)
        self.assertEqual(C.Reading(C.parts('backbone 둘'), [0, 0]).at(0, 1), {0})      # letter by letter in a long word
        # the second place, after an error that shifted the letters
        p = C.compare('하나를 고르고 나서 다음을 봅니다', ['고르고 나서 그리고 또 다음을 봅니다'] * 2)
        self.assertEqual([(x['kind'], x['say'], x['heard'][0]) for x in p],
                         [('missing', '[하나를]고르고나', '[]고르고나'), ('extra', '하나를고[르고나서다음을봅]니다', '고[르고나서그리고또다음을봅]니다')])
        p = C.compare('이 바다로 가는데 지도를 봅니다', ['이 구숙 가는데 지도를 또다시 봅니다'] * 2)
        self.assertEqual([(x['kind'], x['say'], x['heard'][0]) for x in p],
                         [('word', '이[바다로]가는데지', '이[구숙]가는데지'), ('extra', '로가는데[지도를봅니다]', '숙가는데[지도를또다시봅니다]')])


class Hear(unittest.TestCase):
    """The request the Murmur STT services get, and a service that is down."""

    def serve(self, status, body, first=()):
        """A recogniser that answers with the statuses in `first`, then always with status and body."""
        seen, first = [], list(first)
        waits = mock.patch.object(C, 'WAITS', (0, 0))
        waits.start(); self.addCleanup(waits.stop)

        class H(http.server.BaseHTTPRequestHandler):
            def reply(self):
                seen.append((self.path, self.headers.get('content-type', ''),
                             self.rfile.read(int(self.headers.get('content-length') or 0))))
                self.send_response(first.pop(0) if first else status); self.end_headers(); self.wfile.write(body)
            do_GET = do_POST = reply

            def log_message(self, *a):
                pass
        srv = http.server.HTTPServer(('127.0.0.1', 0), H)
        threading.Thread(target=srv.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(srv.server_close); self.addCleanup(srv.shutdown)
        p = mock.patch.object(C, 'EARS', {'a': 'http://127.0.0.1:%d' % srv.server_port})
        p.start(); self.addCleanup(p.stop)
        return seen

    def wav(self):
        f = tempfile.NamedTemporaryFile(suffix='.wav'); self.addCleanup(f.close)
        f.write(b'RIFFsound'); f.flush()
        return f.name

    def test_the_sound_is_sent_and_the_text_comes_back(self):
        seen = self.serve(200, json.dumps({'text': '들린 말'}).encode())
        C.ready()
        self.assertEqual(C.hear('a', self.wav()), '들린 말')
        self.assertEqual(seen[0][0], '/health')
        path, ctype, body = seen[1]
        self.assertEqual(path, '/v1/audio/transcriptions')
        b = ctype.split('boundary=')[1].encode()
        parts = body.split(b'--' + b)
        self.assertEqual(len(parts), 4)
        self.assertIn(b'name="language"\r\n\r\nko\r\n', parts[1])
        self.assertTrue(parts[2].endswith(b'\r\n\r\nRIFFsound\r\n'))

    def test_a_recogniser_short_of_gpu_memory_for_a_moment_is_asked_again(self):
        good = json.dumps({'text': '들린 말'}).encode()
        seen = self.serve(200, good, first=[500, 503])
        self.assertEqual(C.hear('a', self.wav()), '들린 말')
        self.assertEqual(len(seen), 3)
        self.assertEqual(seen[2], seen[0])                  # the sound goes along each time
        for first, asked in (([500] * 3, 3), ([400], 1)):   # not for ever, and not when the request is wrong
            seen = self.serve(200, good, first=first)
            with self.assertRaises(C.EarsOff):
                C.hear('a', self.wav())
            self.assertEqual(len(seen), asked)

    def test_a_failing_or_odd_answer_is_not_a_verdict(self):
        for status, body in ((500, b'{}'), (200, b'not json'), (200, b'{}'), (200, b'[]')):
            self.serve(status, body)
            with self.assertRaises(C.EarsOff):
                C.hear('a', self.wav())

    def test_an_answer_that_breaks_off_is_no_answer(self):
        with mock.patch.object(C.urllib.request, 'urlopen', side_effect=C.http.client.IncompleteRead(b'{')), \
                mock.patch.object(C, 'EARS', {'a': 'http://127.0.0.1:9'}), self.assertRaises(C.EarsOff):
            C.hear('a', self.wav())

    def test_nobody_there(self):
        with mock.patch.object(C, 'EARS', {'a': 'http://127.0.0.1:9'}), self.assertRaises(C.EarsOff):
            C.ready()


class Ears(unittest.TestCase):
    def test_the_murmur_services_unless_others_are_named(self):
        def ears(**env):
            spec = importlib.util.spec_from_file_location('voicecheck_again', C.__file__)
            again = importlib.util.module_from_spec(spec)
            with mock.patch.dict(os.environ, env):
                spec.loader.exec_module(again)
            return again.EARS
        self.assertEqual(ears(PERIPATO_EAR_WHISPER='', PERIPATO_EAR_COHERE=''),
                         {'whisper': 'http://127.0.0.1:8701', 'cohere': 'http://127.0.0.1:8702'})
        self.assertEqual(ears(PERIPATO_EAR_WHISPER='http://a:1', PERIPATO_EAR_COHERE='http://b:2'),
                         {'whisper': 'http://a:1', 'cohere': 'http://b:2'})


class Studio:
    """A voice engine and recognisers that agree with each other: says(text, seed) is what a take really says
    (None: it is cut off)."""

    def __init__(self, says=lambda text, seed: text):
        self.says, self.made, self.heard, self.of, self.off = says, [], [], {}, False

    def synth_raw(self, eid, vid, text, instructions=None, timeout=300, seed=None):
        self.made.append((text, seed))
        said = self.says(text, seed)
        x = tone(0.3, fade=0 if said is None else 0.1)
        x[:20] = np.frombuffer(hashlib.sha1(json.dumps([vid, text, seed]).encode()).digest(), np.uint8) / 2560
        b = io.BytesIO()
        with wave.open(b, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes(np.round(x * 32767).astype('<i2').tobytes())
        self.of[hashlib.sha1(b.getvalue()).hexdigest()] = text if said is None else said
        return b.getvalue()

    def ready(self):
        if self.off:
            raise C.EarsOff('off')

    def hear(self, ear, wav):
        self.ready()
        self.heard.append((ear, C.sha(wav)))
        return self.of[C.sha(wav)]


BAD = '팩터 316개를 모았다.'
WRONG = '팩터 306개를 모았다.'


class Packaging(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name)
        self.d = self.tmp / 'atelier' / '2026.12.23_t' / 'episodes' / '01'
        self.lesson(['하나를 봅니다.', BAD])
        self.out = io.StringIO()

    def lesson(self, texts, glossary=None):
        (self.d / 'scenes' / 's01').mkdir(parents=True, exist_ok=True)
        (self.d / 'outline.json').write_text(json.dumps({'type': 'theory', 'theme': 'sumi', 'title': 't'}), encoding='utf-8')
        (self.d / 'glossary.json').write_text(json.dumps(glossary or {}), encoding='utf-8')
        (self.d / 'scenes' / 's01' / 'script.json').write_text(json.dumps(
            {'lines': [{'who': 'pause', 'text': '', 'sec': 1}] + [{'who': 'peri', 'text': t} for t in texts]}), encoding='utf-8')

    @contextlib.contextmanager
    def at(self, studio):
        with mock.patch.object(V, 'synth_raw', studio.synth_raw), mock.patch.object(C, 'hear', studio.hear), \
                mock.patch.object(C, 'ready', studio.ready), mock.patch.object(V, 'settings', lambda: {'voices': VOICES}), \
                contextlib.redirect_stdout(self.out):
            yield studio

    def package(self, studio, **kw):
        with self.at(studio):
            return P.package(self.d, do_thumbs=False, **kw)

    def run_cli(self, studio, *args):
        """The command itself: its exit message (None: it ended well) and the lesson it published, if any."""
        import runpy
        lessons = self.tmp / 'data' / 'lessons'
        with self.at(studio), mock.patch.object(sys, 'argv', ['package', str(self.d), '--no-thumbs', *args]), \
                mock.patch.object(lessontool, 'LESSONS', lessons), \
                mock.patch.dict(sys.modules):
            sys.modules.pop('peripato.package')
            try:
                runpy.run_module('peripato.package', run_name='__main__')
                said = None
            except SystemExit as e:
                said = str(e)
        return said, sorted(x.name for x in lessons.glob('*')) if lessons.exists() else []

    def wav(self, text=BAD):
        return self.d / 'build' / 'tts' / P.wav_name(text, VOICES['peri'])

    def takes(self):
        f = self.d / 'voice_takes.json'
        return json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}

    def test_good_lines_are_heard_once_and_not_again(self):
        s = Studio()
        self.package(s)
        self.assertEqual(len(s.heard), 4)                       # two lines, two recognisers
        self.assertEqual(self.takes(), {})
        self.package(s)
        self.assertEqual((len(s.heard), len(s.made)), (4, 2))

    def test_a_bad_line_is_spoken_again_until_a_take_passes(self):
        s = Studio(lambda t, seed: t if t != BAD or seed == 2000 else WRONG)
        L = self.package(s)
        self.assertEqual([m for m in s.made if m[0] == BAD], [(BAD, None), (BAD, 1000), (BAD, 2000)])
        self.assertEqual(s.of[C.sha(self.wav())], BAD)
        self.assertEqual(self.takes(), {self.wav().stem: {'who': 'peri', 'say': BAD, 'seed': 2000}})
        self.assertEqual(len(L['scenes'][0]['lines']), 3)
        self.assertEqual([f.name for f in self.wav().parent.glob('*.take*')], [])
        self.assertIn('speaking s01#2 again (seed 2000)', self.out.getvalue())
        self.assertIn('2 new lines heard, 1 spoken again, 0 failed', self.out.getvalue())
        self.package(s)
        self.assertEqual(len(s.made), 4)                        # nothing left to do

    def test_the_new_take_is_what_the_track_plays(self):
        s = Studio(lambda t, seed: t if seed else (WRONG if t == BAD else t))
        with mock.patch.object(P, 'timeline', side_effect=P.timeline) as timeline:
            self.package(s)
        np.testing.assert_array_equal(timeline.call_args.args[1][('peri', BAD)], P.samples(self.wav()))
        self.assertEqual(s.of[C.sha(self.wav())], BAD)

    def test_a_line_both_speakers_say_in_one_voice_changes_for_both(self):
        self.lesson([BAD, 'x'])
        f = self.d / 'scenes' / 's01' / 'script.json'
        f.write_text(json.dumps({'lines': [{'who': 'peri', 'text': BAD}, {'who': 'pato', 'text': BAD}]}), encoding='utf-8')
        s = Studio(lambda t, seed: t if seed else WRONG)
        with mock.patch.dict(VOICES, pato=VOICES['peri']), mock.patch.object(P, 'timeline', side_effect=P.timeline) as timeline:
            self.package(s)
        self.assertEqual(s.made, [(BAD, None), (BAD, 1000)])        # and is made once
        for who in ('peri', 'pato'):
            np.testing.assert_array_equal(timeline.call_args.args[1][(who, BAD)], P.samples(self.wav()))

    def test_a_cut_line_is_caught_although_the_recognisers_hear_it_whole(self):
        s = Studio(lambda t, seed: None if t == BAD and seed is None else t)
        self.package(s)
        self.assertEqual(self.takes()[self.wav().stem]['seed'], 1000)

    def test_the_chosen_take_comes_back_after_the_cache_is_deleted(self):
        s = Studio(lambda t, seed: t if t != BAD or seed == 2000 else WRONG)
        self.package(s)
        before = self.wav().read_bytes()
        shutil.rmtree(self.d / 'build' / 'tts')
        s.made.clear()
        self.package(s)
        self.assertEqual(self.wav().read_bytes(), before)
        self.assertEqual(sorted(s.made, key=str), sorted([('하나를 봅니다.', None), (BAD, 2000)], key=str))

    def test_a_run_that_dies_between_the_new_sound_and_its_seed_leaves_a_good_line(self):
        s = Studio(lambda t, seed: t if t != BAD or seed == 2000 else WRONG)
        with mock.patch.object(C.Takes, 'put', side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.package(s)
        self.package(s)
        self.assertEqual((s.of[C.sha(self.wav())], len(s.made)), (BAD, 4))

    def test_word_times_of_the_old_sound_go_with_it(self):
        s = Studio(lambda t, seed: t if t != BAD or seed == 1000 else WRONG)
        with self.at(s):
            self.wav().parent.mkdir(parents=True)
            P.synth(BAD, VOICES['peri'], self.wav().parent)
        words = self.wav().with_suffix('.words.json')
        words.write_text('{}', encoding='utf-8')
        self.package(s, prune=False)
        self.assertFalse(words.exists())

    def test_no_take_passes_nothing_is_replaced_or_published(self):
        self.assertEqual(self.run_cli(Studio()), (None, ['t-01']))
        track = (self.d / 'build' / 'audio.m4a').read_bytes(), (self.d / 'build' / 'lesson.json').read_bytes()
        published = (self.tmp / 'data/lessons/t-01/build/lesson.json').read_bytes()
        other = '팩터 316개를 다시 모았다.'
        self.lesson(['하나를 봅니다.', other])
        s = Studio(lambda t, seed: '팩터 306개를 다시 모았다.' if t == other else t)
        said, _ = self.run_cli(s)
        self.assertEqual(((self.d / 'build' / 'audio.m4a').read_bytes(), (self.d / 'build' / 'lesson.json').read_bytes()), track)
        self.assertEqual((self.tmp / 'data/lessons/t-01/build/lesson.json').read_bytes(), published)
        for part in ('s01#2', '페리', '대본: ' + other, '들린 말(whisper): 팩터 306개를 다시', '들린 말(cohere): 팩터 306개를 다시',
                     str(self.wav(other)), '--voice-ok s01#2'):
            self.assertIn(part, said)
        self.assertEqual(len(s.made), 4)
        self.assertIn('s01#2', self.run_cli(s)[0])              # the next run says so again, without speaking again
        self.assertEqual(len(s.made), 4)

    def test_a_person_accepts_the_reported_sound(self):
        s = Studio(lambda t, seed: WRONG if t == BAD else t)
        self.assertIn('s01#2', self.run_cli(s)[0])
        self.assertEqual(self.run_cli(s, '--voice-ok', 's01#2'), (None, ['t-01']))
        self.assertEqual(self.run_cli(s), (None, ['t-01']))        # and it stays accepted
        self.assertEqual((self.tmp / 'data/lessons/t-01/voice_takes.json').read_bytes(),
                         (self.d / 'voice_takes.json').read_bytes())
        self.wav().unlink()                                      # another sound: it is asked again
        s2 = Studio(lambda t, seed: '팩터 206개를 모았다.' if t == BAD else t)
        s2.synth_raw = lambda *a, _r=s2.synth_raw, **k: _r(a[0], 'other', *a[2:], **k)
        s2.of.update(s.of)
        self.assertIn('s01#2', self.run_cli(s2)[0])

    def test_only_reported_lines_can_be_accepted(self):
        s = Studio(lambda t, seed: WRONG if t == BAD else t)
        for name in ('s01#2', 's01#1', 's09#0', 'nonsense'):    # nothing was reported yet
            self.assertIn(name, self.run_cli(s, '--voice-ok', name)[0])
        self.assertEqual(s.made, [])
        self.run_cli(s)
        self.assertIn('s01#1', self.run_cli(s, '--voice-ok', 's01#2', 's01#1')[0])
        self.assertEqual(self.takes(), {})                      # all or none

    def test_a_line_whose_other_takes_were_not_tried_yet_is_not_reported(self):
        s = Studio(lambda t, seed: WRONG if t == BAD else t)
        self.run_cli(s)
        f = C.record(self.wav())
        rec = json.loads(f.read_text(encoding='utf-8'))
        f.write_text(json.dumps({**rec, 'tried': []}), encoding='utf-8')        # an interrupted run leaves this
        self.assertIn('s01#2', self.run_cli(s, '--voice-ok', 's01#2')[0])
        f.write_text(json.dumps({**rec, 'tried': [1000]}), encoding='utf-8')
        self.assertIn('s01#2', self.run_cli(s, '--voice-ok', 's01#2')[0])
        f.write_text(json.dumps({**rec, 'heard': {ear: BAD for ear in C.EARS}}), encoding='utf-8')     # nothing wrong with it
        self.assertIn('s01#2', self.run_cli(s, '--voice-ok', 's01#2')[0])
        self.assertEqual(self.takes(), {})

    def test_recognisers_off_stops_before_the_synthesis(self):
        s = Studio(); s.off = True
        said, published = self.run_cli(s)
        self.assertIn('--no-voice-check', said)
        self.assertEqual((s.made, published), ([], []))

    def test_recognisers_that_go_off_halfway_publish_nothing_and_the_lines_wait(self):
        s = Studio()
        with mock.patch.object(s, 'ready', lambda: None), mock.patch.object(s, 'hear', mock.Mock(side_effect=C.EarsOff('off'))):
            self.assertEqual(self.run_cli(s)[1], [])
        self.assertEqual(self.run_cli(s), (None, ['t-01']))
        self.assertEqual((len(s.made), len(s.heard)), (2, 4))

    def test_without_the_check_it_says_so_and_the_lines_wait_for_the_next_time(self):
        s = Studio(lambda t, seed: WRONG if t == BAD else t); s.off = True
        self.assertEqual(self.run_cli(s, '--no-voice-check'), (None, ['t-01']))
        self.assertIn('새로 합성한 2줄', self.out.getvalue())
        self.assertNotIn('통과하지 못한 줄', self.out.getvalue())
        s.off = False
        self.assertIn('s01#2', self.run_cli(s)[0])
        self.assertEqual(self.run_cli(s, '--no-voice-check'), (None, ['t-01']))       # now it is known to be wrong
        self.assertIn('통과하지 못한 줄 1개가 그대로 들어갔습니다: s01#2', self.out.getvalue())
        self.run_cli(s, '--voice-ok', 's01#2')
        self.out.truncate(0)
        self.run_cli(s, '--no-voice-check')
        self.assertNotIn('통과하지 못한 줄', self.out.getvalue())

    def test_lines_made_before_the_check_are_left_alone(self):
        s = Studio(lambda t, seed: WRONG if t == BAD else t)
        self.package(s, check=False)
        for f in self.wav().parent.glob('*.check.json'):
            f.unlink()
        self.package(s, check=False)
        self.assertIn('새로 합성한 0줄', self.out.getvalue())       # they are not new
        s.off = True
        self.package(s)                                          # no recogniser is needed either
        self.assertEqual((s.heard, len(s.made)), ([], 2))
        self.assertIn('2 lines are older than the check', self.out.getvalue())

    def test_a_wav_put_in_by_hand_is_heard(self):
        s = Studio()
        self.package(s)
        n = len(s.heard)
        self.wav().write_bytes(s.synth_raw('ming', 'v01', BAD, seed=77))
        self.package(s)
        self.assertEqual(len(s.heard), n + 2)

    def test_every_line_of_a_long_lesson_is_heard(self):
        self.lesson(['%s번째 줄입니다.' % C.sino(n) for n in range(1, 44)])
        s = Studio()
        self.package(s)
        self.assertEqual(len(s.heard), 43 * 2)
        self.assertIn('43 new lines heard, 0 spoken again, 0 failed', self.out.getvalue())

    def test_a_broken_record_means_hearing_the_line_again(self):
        s = Studio()
        self.package(s)
        C.record(self.wav()).write_text('{"sha": ', encoding='utf-8')
        s.heard.clear()
        self.package(s)
        self.assertEqual(len(s.heard), 2)

    def test_records_and_takes_of_lines_the_script_dropped_go(self):
        s = Studio(lambda t, seed: t if t != BAD or seed else WRONG)
        self.package(s)
        self.assertEqual(len(self.takes()), 1)
        self.lesson(['하나를 봅니다.'])
        self.package(s)
        self.assertEqual(self.takes(), {})
        self.assertEqual(sorted(f.name for f in self.wav().parent.iterdir()),
                         sorted([self.wav('하나를 봅니다.').name, self.wav('하나를 봅니다.').stem + '.check.json']))

    def test_the_same_line_twice_is_reported_at_both_places(self):
        self.lesson([BAD, '하나를 봅니다.', BAD])
        said, _ = self.run_cli(Studio(lambda t, seed: WRONG if t == BAD else t))
        self.assertIn('s01#1 s01#3', said)

    def test_a_sign_without_a_reading_is_refused_before_any_synthesis(self):
        self.lesson(['폭은 2σ입니다.'])
        s = Studio()
        self.assertIn('s01 line 1: σ', self.run_cli(s)[0])
        self.assertEqual(s.made, [])
        self.lesson(['폭은 2σ입니다.'], {'σ': ' 시그마'})
        self.assertIsNone(self.run_cli(s)[0])

    def test_lint_lists_the_signs_the_packager_refuses(self):
        self.lesson(['폭은 2σ, 값은 3 ≤ 4.'])
        with contextlib.redirect_stdout(self.out):
            lessontool.lint(self.d)
        for c in 'σ≤':
            self.assertIn("s01 line 1: the sign '%s' has no reading" % c, self.out.getvalue())
        self.assertEqual(lessontool.unread('가나 "다", 3.5%~4 · keep_tile… (라)!? 힣ㄱㅣ'), [])


class Revoice(unittest.TestCase):
    """The web app's re-voice goes through the same check."""

    def test_a_lesson_with_a_bad_line_keeps_its_old_voice_and_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            for lid, text in (('a', BAD), ('b', '하나를 봅니다.')):
                (root / lid / 'scenes' / 's01').mkdir(parents=True)
                (root / lid / 'build').mkdir()
                (root / lid / 'build' / 'lesson.json').write_text('{"old": 1}', encoding='utf-8')
                (root / lid / 'outline.json').write_text('{"type": "theory", "title": "t"}', encoding='utf-8')
                (root / lid / 'scenes' / 's01' / 'script.json').write_text(
                    json.dumps({'lines': [{'who': 'peri', 'text': text}]}), encoding='utf-8')
            s = Studio(lambda t, seed: WRONG if t == BAD else t)
            state = {'running': True, 'done': 0, 'total': 2, 'errors': [], 'current': None}
            with mock.patch.object(V, 'synth_raw', s.synth_raw), mock.patch.object(C, 'hear', s.hear), \
                    mock.patch.object(C, 'ready', s.ready), mock.patch.object(V, 'settings', lambda: {'voices': VOICES}), \
                    mock.patch.dict(RS._state, state), mock.patch('builtins.print'), mock.patch.object(RS.traceback, 'print_exc'):
                RS._run([('a', 'A'), ('b', 'B')], root)
                got = RS.state()
            self.assertEqual([e['id'] for e in got['errors']], ['a'])
            self.assertIn('s01#0', got['errors'][0]['error'])
            self.assertEqual((root / 'a/build/lesson.json').read_text(encoding='utf-8'), '{"old": 1}')
            self.assertIn('scenes', json.loads((root / 'b/build/lesson.json').read_text(encoding='utf-8')))

    def test_it_does_not_start_without_the_recognisers(self):
        with mock.patch.object(V, 'synth_raw') as engine, mock.patch.object(C, 'ready', side_effect=C.EarsOff('off')), \
                self.assertRaises(OSError):
            RS.check_engines(VOICES)
        engine.assert_not_called()


class Seed(unittest.TestCase):
    def test_the_seed_reaches_the_engine_only_when_there_is_one(self):
        sent = []

        def urlopen(req, timeout):
            sent.append(json.loads(req.data)); return io.BytesIO(b'wav')
        with mock.patch.object(V, 'engine', lambda e: {'url': 'http://x', 'voices': []}), \
                mock.patch.object(V.urllib.request, 'urlopen', urlopen):
            V.synth_raw('ming', 'v01', '하나')
            V.synth_raw('ming', 'v01', '하나', seed=0)
        self.assertEqual([b.get('seed', '-') for b in sent], ['-', 0])


if __name__ == '__main__':
    unittest.main()
