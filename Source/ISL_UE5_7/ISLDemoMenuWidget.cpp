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

void UISLDemoMenuWidget::HandleExitClicked()
{
	UKismetSystemLibrary::QuitGame(this, GetOwningPlayer(), EQuitPreference::Quit, false);
}
