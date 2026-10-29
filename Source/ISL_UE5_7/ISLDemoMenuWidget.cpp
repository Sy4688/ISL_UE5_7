// Fill out your copyright notice in the Description page of Project Settings.


#include "ISLDemoMenuWidget.h"

#include "ISLController.h"
#include "Components/Button.h"
#include "Components/TextBlock.h"
#include "Kismet/KismetSystemLibrary.h"

void UISLDemoMenuWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();

	Button_Play->OnClicked.AddDynamic(this, &UISLDemoMenuWidget::HandlePlayClicked);
	Button_Stop->OnClicked.AddDynamic(this, &UISLDemoMenuWidget::HandleStopClicked);
	if (Button_Exit)
	{
		Button_Exit->OnClicked.AddDynamic(this, &UISLDemoMenuWidget::HandleExitClicked);
	}
	if (Button_Quality)
	{
		Button_Quality->OnClicked.AddDynamic(this, &UISLDemoMenuWidget::HandleQualityClicked);
	}
}

void UISLDemoMenuWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);

	const FString Sign = Controller ? Controller->GetCurrentSignName() : FString();
	const FString Sentence = Controller ? Controller->GetTestSubtitleText() : FString();
	if (!Sentence.IsEmpty() || Sign.IsEmpty())
	{
		ShownSentence = Sentence;
	}

	if (Text_Sentence)
	{
		Text_Sentence->SetText(FText::FromString(ShownSentence.ToUpper()));
	}
	if (Text_Sign)
	{
		Text_Sign->SetText(FText::FromString(Sign.ToUpper()));
	}
	if (Text_Quality)
	{
		static const TCHAR* LevelNames[] = { TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Epic") };
		const int32 Level = Controller ? Controller->GetQualityLevel() : -1;
		Text_Quality->SetText(FText::FromString(FString::Printf(TEXT("Quality: %s"), Level >= 0 && Level <= 3 ? LevelNames[Level] : TEXT("Auto"))));
	}
}

void UISLDemoMenuWidget::HandlePlayClicked()
{
	if (Controller)
	{
		Controller->PlayTestSentences(DemoSpeed);
	}
}

void UISLDemoMenuWidget::HandleStopClicked()
{
	if (Controller)
	{
		Controller->StopSubtitleFile();
	}
}

void UISLDemoMenuWidget::HandleQualityClicked()
{
	if (Controller)
	{
		// From a benchmark mix (-1) this starts at Low.
		Controller->SetQualityLevel((Controller->GetQualityLevel() + 1) % 4);
	}
}

void UISLDemoMenuWidget::HandleExitClicked()
{
	UKismetSystemLibrary::QuitGame(this, GetOwningPlayer(), EQuitPreference::Quit, false);
}
